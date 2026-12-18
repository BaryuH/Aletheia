# Aletheia · Image Forensics

![A detective looking through a magnifying glass](public/assets/aletheia-cover.webp)

Aletheia is a research workbench for detecting and localizing three forms of image manipulation: splicing, copy–move and AI inpainting. It brings JPEG structure, sensor noise and learned image features into a common evaluation pipeline while preserving the original encoded image as evidence.

**Project status:** The dataset loaders, benchmark CLI and Streamlit workbench are operational. The [JPEG analyzer](docs/jpeg_struct.md) implements ELA, JPEG Ghost and double quantization. The other two analyzers and the fusion engine expose interfaces only. A missing score means *no verdict*, not an authentic image.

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

The benchmark writes JSON reports to `outputs/`; the aggregation command prints a CSV summary. Until analyzers produce evidence, the reports record abstentions rather than detection scores.

## Documentation

- [Dataset layout and annotation rules](data/README.md)
- [Runtime defaults](configs/default.yaml) and [dataset paths](configs/datasets.yaml)
- [Workbench usage](app/README.md)
- [Team benchmark protocol: splits, threshold selection, fusion and reporting (Vietnamese)](PHANCONG.md#quy-trình-benchmark-chung)
- [Team responsibilities and data acquisition guide (Vietnamese)](PHANCONG.md)
