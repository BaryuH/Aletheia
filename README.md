# Aletheia · Image Forensics

![A detective looking through a magnifying glass](public/assets/aletheia-cover.webp)

Aletheia is a research workbench for detecting and localizing three forms of image manipulation: splicing, copy–move and AI inpainting. It brings JPEG structure, sensor noise and learned image features into a common evaluation pipeline while preserving the original encoded image as evidence.

**Project status:** The dataset loaders, benchmark CLI and Streamlit workbench are operational. The [JPEG analyzer](docs/jpeg_struct.md) implements ELA, JPEG Ghost and double quantization. The AI-deep analyzer requires a trained checkpoint supplied to the benchmark. Copy–move and fusion still abstain. A missing score means *no verdict*, not an authentic image.

## Quick start

Use **Python 3.12** for development. From the repository root, create and activate a virtual environment, then install the package and run its tests:

```sh
python -m pip install -e ".[dev,app]"
python -m pytest
```

To inspect an individual image, start the local workbench:

```sh
python -m streamlit run app/streamlit_app.py --server.address localhost
```

To try the benchmark, first [stage the validation IDs](data/README.md#frozen-benchmark-splits), then run:

```sh
aletheia-benchmark --dataset casia2 --data-root data/raw/validation --analyzers jpeg_struct --attack none --output-dir outputs/validation
aletheia-aggregate --output-dir outputs/validation
```

The benchmark writes JSON reports to `outputs/`; the aggregation command prints a CSV summary. Without a checkpoint, `ai_deep` reports abstentions.

## Train and evaluate AI inpainting localization

### One command on Colab

Select a GPU runtime with Python 3.12, mount Drive, and install the checkout with `python -m pip install -e ".[deep]"`. If the repo and both publisher ZIPs are under `MyDrive/cs232-aletheia`, run:

```sh
base=/content/drive/MyDrive/cs232-aletheia
python -m aletheia.analyzers.ai_deep.run_ai_deep \
  --autosplice "$base/AutoSplice.zip" --cocoglide "$base/CocoGlide.zip" \
  --work-dir /content --output-dir "$base/runs" --device cuda
```

The runner stages both frozen manifests on local storage, trains RGB, SRM, and RGB+SRM on AutoSplice, and writes separate AutoSplice and CocoGlide JSON/CSV results on Drive. To evaluate CocoGlide without retraining, omit `--autosplice` and pass `--checkpoints-from` with the previous run directory that contains `rgb/`, `srm/`, and `rgb-srm/`. The runner checks that those checkpoints' training reports use the official AutoSplice train and validation IDs. Keep `--save-predictions` off unless you need full-resolution heatmaps and masks on disk.

### Run the stages separately

For shared results, stage the [frozen AutoSplice IDs](data/README.md#frozen-benchmark-splits) from the extracted release. The staging command checks the IDs with the dataset loader and puts the manifest's `validation` rows under `val/` for the trainer. Use a new output directory; it does not overwrite existing splits.

```sh
python -m pip install -e ".[deep]"
python -m aletheia.datasets.stage_autosplice --source /content/AutoSplice --output-root /content/autosplice-split
python -m aletheia.analyzers.ai_deep.train --variant rgb --split-root /content/autosplice-split --device auto
python -m aletheia.analyzers.ai_deep.train --variant srm --split-root /content/autosplice-split --device auto
python -m aletheia.analyzers.ai_deep.train --variant rgb-srm --split-root /content/autosplice-split --device auto
```

The paths above are for Colab with the repo as the working directory. Locally, replace `/content/AutoSplice` with the folder containing `Authentic`, `Forged_JPEG75`, and `Mask`, and use a fresh output directory such as `data/raw/autosplice-split`.

To check the training path quickly, add `--epochs 1 --image-size 64 --limit-per-class 8`. The SRM branch uses fixed spatial high-pass residuals. The training report's FFT summary compares the high-frequency power fraction on validation; it is a diagnostic, not a second spatial input to the model. Training reads `train` and `val` only and prints the path of its new `best.pt` under `outputs/ai-deep/`. Choose a CUDA-enabled PyTorch build before using `--device cuda`.

For each trained checkpoint, pass its printed path to the benchmark on the same `test` split:

```sh
aletheia-benchmark --dataset autosplice --analyzers ai_deep --data-root /content/autosplice-split/test --ai-deep-checkpoint path/to/best.pt --prediction-dir outputs/ai-deep-predictions
aletheia-aggregate --output-dir outputs
```

The benchmark uses the checkpoint's validation thresholds and reports the variant. `--prediction-dir` is optional; it saves full-resolution float heatmaps and binary masks for the run. The image score is the mean of the top 1% of probabilities on the model grid. Pixel metrics use the heatmap resized to the original image dimensions and are computed only on images with ground-truth masks.

## Documentation

- [Dataset layout and annotation rules](data/README.md)
- [Runtime defaults](configs/default.yaml) and [dataset paths](configs/datasets.yaml)
- [Workbench usage](app/README.md)
- [Team benchmark protocol: splits, threshold selection, fusion and reporting (Vietnamese)](PHANCONG.md#quy-trình-benchmark-chung)
- [Team responsibilities and data acquisition guide (Vietnamese)](PHANCONG.md)
