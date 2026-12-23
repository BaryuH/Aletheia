# Aletheia · Image Forensics

![A detective looking through a magnifying glass](public/assets/aletheia-cover.webp)

Aletheia is a research workbench for detecting and localizing three forms of image manipulation: splicing, copy–move and AI inpainting. It brings JPEG structure, sensor noise and learned image features into a common evaluation pipeline while preserving the original encoded image as evidence.

**Project status:** The dataset loaders, benchmark CLI and Streamlit workbench are operational. The [JPEG analyzer](docs/jpeg_struct.md) implements ELA, JPEG Ghost and double quantization. The [copy–move analyzer](docs/copymove_noise.md) detects duplicated regions. The [AI-deep analyzer](docs/ai_deep.md) uses a trained checkpoint for inference and benchmarking. Image-level fusion (`--fusion`) averages the available analyzer scores for each image; it abstains only when all selected analyzers do. A missing score means *no verdict*, not an authentic image.

## Quick start

Use **Python 3.12** for development. From the repository root, create and activate a virtual environment, then install the package and run its tests:

```sh
python -m pip install -e ".[dev,app]"
python -m pytest
```

For the [Vietnamese image-forensics web demo](app/README.md), upload a JPEG/PNG or try the built-in parking-lot pair. The app shows image-level fusion, per-analyzer scores and selectable evidence overlays. To enable the epoch-9 AI checkpoint, see the [checkpoint setup](app/README.md).

```sh
python -m streamlit run app/streamlit_app.py
```

To try the benchmark, first [stage the validation IDs](data/README.md#frozen-benchmark-splits), then run:

```sh
aletheia-benchmark --dataset casia2 --data-root data/raw/validation --analyzers jpeg_struct copymove_noise --fusion --sample-scores --attack none --output-dir outputs/validation
aletheia-aggregate --output-dir outputs/validation
```

The benchmark writes a JSON report; the aggregation command prints a CSV summary. `--sample-scores` saves scores and labels by sample ID for auditing, not image bytes. `analyzers.fusion.contributors_histogram` counts how many input modules scored each image. Fusion reports no pixel metrics. To include AI-deep, select `ai_deep` and pass `--ai-deep-checkpoint`; without weights it abstains. The default fusion threshold of `0.5` is not a validation-selected threshold.

For the four-dataset paired test with locked thresholds, see [robustness profiles and evaluation protocol](docs/robustness-profiles.md).

## AI-deep pipeline

### Training

The trainer selects a YAML file using `--variant`. The epoch limits match the checkpoints in the [AI-deep submission](docs/ai_deep.md#63-bộ-checkpoint-bàn-giao-theo-iou-cocoglide).


| Variant | Training configuration                       | Batch size | Submitted checkpoint |
| ------- | -------------------------------------------- | ----------: | -------------------- |
| RGB     | [rgb.yaml](configs/ai_deep/rgb.yaml)         | 64         | `rgb-256-e068`       |
| SRM     | [srm.yaml](configs/ai_deep/srm.yaml)         | 64         | `srm-256-e020`       |
| RGB+SRM | [rgb-srm.yaml](configs/ai_deep/rgb-srm.yaml) | 64         | `rgb-srm-256-e009`   |


The current configurations train for 68, 20, and 9 epochs respectively, with early stopping disabled. All three use 256×256 input, a learning rate of `0.001`, and seed 42. The original experiments allowed up to 100 epochs with patience 10 and used batch sizes 64, 32, and 32. For a custom run, `--config experiment.yaml` can override selected fields from the variant file. Explicit command-line flags take priority. Use `--patience` if you want to enable early stopping.

#### Run the pipeline locally

From the repo root, install the training dependencies and pass the publisher ZIPs or already staged dataset directories:

```sh
python -m pip install -e ".[deep]"
python -m aletheia.analyzers.ai_deep.run_ai_deep --autosplice data/raw/AutoSplice.zip --cocoglide data/raw/CocoGlide.zip --output-dir outputs --device auto
```

The runner stages both frozen manifests, trains each variant with its own configuration on AutoSplice, and writes separate AutoSplice and CocoGlide JSON/CSV results. A `--config` file or explicit training flags apply to all three variants in this command. To evaluate CocoGlide without retraining, omit `--autosplice` and pass `--checkpoints-from` with the previous run directory that contains `rgb/`, `srm/`, and `rgb-srm/`. The runner checks the training reports against the official AutoSplice train and validation IDs. Use `--save-predictions` to export full-resolution heatmaps and masks.

#### Train the variants separately

For shared results, stage the [frozen AutoSplice IDs](data/README.md#frozen-benchmark-splits) from the extracted release. The staging command checks the IDs with the dataset loader and puts the manifest's `validation` rows under `val/` for the trainer. Use a new output directory; it does not overwrite existing splits.

```sh
python -m pip install -e ".[deep]"
python -m aletheia.datasets.stage_autosplice --source data/raw/AutoSplice_ --output-root data/raw/autosplice-split
python -m aletheia.analyzers.ai_deep.train --variant rgb --split-root data/raw/autosplice-split --device auto
python -m aletheia.analyzers.ai_deep.train --variant srm --split-root data/raw/autosplice-split --device auto
python -m aletheia.analyzers.ai_deep.train --variant rgb-srm --split-root data/raw/autosplice-split --device auto
```

The staging source contains `Authentic`, `Forged_JPEG75`, and `Mask`. To save the validation-best checkpoint at each ten-epoch milestone, add `--benchmark-every 10` to each training command. Supply the saved `best-epoch-*.pt` file to the benchmark when evaluating a milestone.

To check the training path quickly, add `--epochs 1 --image-size 64 --batch-size 8 --workers 0 --limit-per-class 8`. The SRM branch uses fixed spatial high-pass residuals. The training report's FFT summary compares the high-frequency power fraction on validation. Training reads `train` and `val` only and prints the path of its new `best.pt` under `outputs/ai-deep/`. Choose a CUDA-enabled PyTorch build before using `--device cuda`.

### Inference

#### Run inference on one image

From the repo root, use a trained `best.pt` or `best-epoch-*.pt` checkpoint and an image:

```sh
python -m pip install -e ".[deep]"
python -m aletheia.analyzers.ai_deep.infer --image path/to/image.jpg --checkpoint path/to/best.pt --output-dir outputs/ai-deep-inference
```

The command prints the image score and predicted label, then saves `heatmap.npy`, `heatmap.png`, and `mask.png` at the input image dimensions. The checkpoint supplies the model variant, input size, and both validation thresholds. The device defaults to `auto`. Set `--device cpu` or `--device cuda` to choose explicitly.

#### Benchmark a test split

To score a staged test set and export predictions, pass the trained checkpoint to the benchmark:

```sh
aletheia-benchmark --dataset autosplice --analyzers ai_deep --data-root data/raw/autosplice-split/test --ai-deep-checkpoint path/to/best.pt --prediction-dir outputs/ai-deep-predictions
aletheia-aggregate --output-dir outputs
```

The benchmark uses the checkpoint's validation thresholds and reports the variant. `--prediction-dir` is optional; it saves full-resolution float heatmaps and binary masks for the run. The image score is the mean of the top 1% of probabilities on the model grid. Pixel metrics use the heatmap resized to the original image dimensions and are computed only on images with ground-truth masks.

## Documentation

- [Dataset layout and annotation rules](data/README.md)
- [Runtime defaults](configs/default.yaml) and [dataset paths](configs/datasets.yaml)
- [Workbench usage](app/README.md)
- [Team benchmark protocol: splits, threshold selection, fusion and reporting (Vietnamese)](PHANCONG.md#quy-trình-benchmark-chung)
- [Team responsibilities and data acquisition guide (Vietnamese)](PHANCONG.md)
