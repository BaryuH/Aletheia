# Aletheia · Image Forensics

A multi-view research workbench for splicing, copy–move and AI inpainting. This repository is the integration baseline, **not a trained detector**. The runnable path is dataset → original encoded bytes + decoded RGB → registered analyzer → benchmark JSON → CSV summary. The workbench uses the same registry for individual uploads. Analyzer stubs return no verdict; no confidence scores or masks are fabricated.

## Quick start

**Team interpreter: Python 3.12** (`.python-version`) on local machines and Kaggle. Package compatibility is `>=3.10,<3.13`; that range is not a recommendation to develop on different versions. Check `python --version` in the active kernel/environment. A notebook's preinstalled interpreter is not changed by `.python-version`.

From the repository root:

```sh
# Windows: py -3.12 -m venv .venv ; then .venv\Scripts\Activate.ps1 in PowerShell
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,app]"
python -m pytest
```

For a headless Kaggle notebook, install `-e .` with the kernel interpreter; GPU, model weights and UI dependencies are not required. Stage one of the four datasets as described in [data/README.md](data/README.md). For read-only Kaggle Inputs, point `--data-root` at the staged parent under `/kaggle/input/` and `--output-dir` at a writable folder under `/kaggle/working/`.

```sh
aletheia-benchmark --dataset casia2 --analyzers jpeg_struct copymove_noise --attack none
aletheia-aggregate --output-dir outputs
python -m streamlit run app/streamlit_app.py --server.address localhost
```

Omit `--analyzers` for all three. Datasets: `casia2`, `columbia`, `comofod`, `autosplice` (also used for a staged CocoGlide collection). Use `--config` / `--dataset-config` to select other YAML files. The repo-owned default configs resolve from the working directory. For benchmark runtime paths: CLI overrides exported `ALETHEIA_DATA_ROOT` / `ALETHEIA_OUTPUT_DIR`, then `configs/default.yaml`. `.env.example` documents variables; no implicit `.env` loading. `none` is the only executable attack profile. Other perturbations and PDF export reserve interfaces only.

## Shared contracts

- `ImageSample` is a lazy descriptor: dataset-local ID, `Path`, optional image label (`0` authentic, `1` manipulated) and optional mask path. Missing annotation is **not** a clean mask.
- `BaseForensicAnalyzer.analyze(LoadedImage) → ForensicResult`. `LoadedImage.raw_bytes` is the exact encoded evidence, not decoded bytes or a reconstructed JPEG. `rgb` is read-only `uint8[H,W,3]` in stored orientation: no EXIF autorotation. Decode only a single JPEG/PNG/TIFF/BMP/WebP/Netpbm frame (≤64 MiB encoded, ≤32 million pixels).
- `ForensicResult` carries the analyzer ID, optional manipulation score `[0,1]`, optional floating-point heatmap `[H,W]` in `[0,1]`, and details. Missing score = image-level abstention. Do not return a zero heatmap to mean “not implemented”. Localizations use input coordinates; ground-truth masks are single-channel, zero for background and nonzero for edited pixels.
- Metrics use inclusive thresholds. Image ROC-AUC gives ties half credit and is undefined for a single class. Undefined/unavailable metrics serialize as `null`. Image F1 with no positive truth or decision is `0`. For annotated all-background masks, empty/empty overlap gives pixel IoU and F1 of `1`; constant marginals give MCC of `0`. Do not compare scores without their evaluation coverage.

## Working in parallel

| Owner | Edit independently | Deliverable |
|---|---|---|
| Member 1 | `src/aletheia/analyzers/jpeg_struct/` | JPEG structure, provenance and compression evidence |
| Member 2 | `src/aletheia/analyzers/copymove_noise/` | Copy–move pairs and sensor/noise maps |
| Member 3 | `src/aletheia/analyzers/ai_deep/` | Spectral evidence and dual-stream segmentation |
| Member 4 | `src/aletheia/{fusion,attacks,reporting}/`, `benchmarks/`, `app/` | Fusion, robustness measurements, workbench and reports |

Branch from the same scaffold revision. Keep experiments, fixtures and tests module-specific (e.g. `tests/test_jpeg_struct.py`). Existing analyzer names are already registered: replace the stub inside the owned directory. Keep heavyweight imports and optional model dependencies out of shared imports. Coordinate changes to `core/`, dataset adapters, registry keys, shared config and package dependencies in separate integration PRs. Raw datasets, weights, local environment files and generated results stay off Git.
