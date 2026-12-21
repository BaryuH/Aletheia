# Stage local datasets

Obtain each dataset under its own license. The loaders never download, extract or modify data. Stage **one release, subset and split per dataset directory**. Copy or link original image files without decoding or re-saving them: re-encoding destroys compression evidence. This is an explicit local interchange layout, not an assertion about the contents of every release archive.

With the supplied `configs/datasets.yaml`, the expected layout is:

```text
data/raw/
  casia2/
    Au/             # authentic images
    Tp/             # tampered images
    masks/          # optional; region masks for Tp only
  columbia/
    4cam_auth/      # authentic images
    4cam_splc/      # spliced images
    masks/          # optional; filled spliced-region masks only
  comofod/          # flat baseline set; no subfolders
    00001_O.png     # original (label 0)
    00001_F.png     # forged (label 1)
    00001_B.png     # optional binary region mask for 00001_F.png
  autosplice/
    authentic/      # real images for the selected split
    manipulated/    # AI-edited images for that split
    masks/          # optional; region masks for manipulated only
```

## Map release files to the staging layout

- **CASIA v2.0:** Copy the authentic images into `Au` and tampered images into `Tp`. To include supplemental ground truth, rename the mask to match the corresponding `Tp` image stem (e.g. `Tp/scene07.tif` → `masks/scene07.png`, not `scene07_gt.png`). Do not infer pairings from directory order.
- **Columbia Uncompressed:** Use the authentic and spliced **image** sets, not an edge-map folder as an image class. A colored edge annotation or outline is not a filled binary region mask. Only stage `masks/` when verified region ground truth is available; otherwise omit it.
- **CoMoFoD:** Stage a single baseline size group. For every case stage both `<case>_O` and `<case>_F`, and optionally `<case>_B` (the binary mask, never the `_M` visualization). Do not mix postprocessed variants, masks, or preview files into the sample pool. If evaluating an archive variant separately, build a fresh staging root with its own correctly paired originals/forgeries and only valid, aligned binary masks.
- **AutoSplice / CocoGlide:** Use their respective loader IDs `autosplice` and `cocoglide`. Both use `authentic/`, `manipulated/` and optional `masks/` inside their own dataset folder. Keep the image basenames in the frozen manifests.

## Pairing, validation and reproducibility

Image folders are flat. Create **both** class directories even for a single-class split; at least one image is required. Authentic images are label `0`, manipulated images label `1`. Supported image suffixes: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.tif`, `.tiff`, `.pgm`, `.ppm` (case-insensitive). Stage only the intended files in these folders; dot-prefixed entries are ignored. Visible nested directories, readmes, variant files in CoMoFoD, etc. do not belong there.

Masks are optional **per image**; leave an unavailable annotation absent. A missing mask is not a black mask. Use a single-channel lossless grayscale `.png`, `.bmp`, `.tif`, `.tiff` or `.pgm` in the image's **stored orientation and dimensions**, not its EXIF display orientation. Zero means background; nonzero means edited. For a published RGB or paletted region annotation, use the publisher's class legend to explicitly map edited-region colors/indices to `255` and background to `0`, and export the result as a grayscale (not palette) image without resizing. Do not blindly convert colors to luminance or count colored outlines, watermarks or legends as edits. If a reliable region mask cannot be derived, leave it absent.

Matching uses the complete filename stem (case-insensitive) within a class, or the complete CoMoFoD case identifier. Two files in the same class with the same stem, multiple mask candidates, unmatched masks or incomplete CoMoFoD pairs are errors. The same stem in both class folders is allowed; the mask is assigned only to the manipulated image.

Iteration checks filenames and associations before yielding samples; no pixels or raw image bytes are read by the loader. Folder datasets emit authentic then manipulated images sorted by case-folded stem. CoMoFoD sorts by case-folded case identifier and emits original then forged. Sample IDs are `<dataset-id>/<path-relative-to-dataset-directory>` with `/` separators; they do not depend on the machine's absolute paths. Keep a local provenance record of the source release, split, renames and any mask conversions **outside** the staging folders.

## Frozen benchmark splits

Use the CSVs below as the shared assignments; do not draw another random split. `sample_id` is the exact loader ID, `source_group` links related samples, and `split` is `train`, `validation` or `test`. Counts are images, not masks or groups.

| Manifest | Train | Validation | Test |
|---|---:|---:|---:|
| [CASIA v2.0 JPEG](splits/casia2.csv) | — | 1,900 | 7,601 |
| [CoMoFoD small baseline](splits/comofod.csv) | — | 80 | 320 |
| [AutoSplice JPEG-75](splits/autosplice.csv) | 4,123 | 895 | 876 |
| [CocoGlide](splits/cocoglide.csv) | — | — | 1,024 |

Stage the rows for each split under a separate parent, e.g. `data/raw/validation/casia2/Au/...`. Pass `--data-root data/raw/validation` for tuning and `--data-root data/raw/test` for final scoring. The loader reads the directory, **not** the CSV: its emitted IDs must match the selected rows exactly. Masks and generated attack variants inherit the image's split; they are not additional baseline samples. Train the deep model only on `train`; choose thresholds only on `validation`, including for fixed-rule fusion.

- **CASIA:** IDs are the JPEG-signature subset of the [corrected release](https://github.com/SunnyHaze/CASIA2.0-Corrected-Groundtruth) recorded in [PR #1](https://github.com/BaryuH/Aletheia/pull/1), run `bd618f64c8fa492eac33430c7eaed715`. Keep original basenames. Groups join known host/donor IDs and duplicate originals; the host named `xxx00002` is unknown. Validation contains 1,487 authentic and 413 tampered images; test contains 5,950 and 1,651. The prior run examined the entire pool, so this is a retrospective split, not a previously unseen test set.
- **CoMoFoD:** use the [VCL small category](https://www.vcl.fer.hr/comofod/download.html), `CoMoFoD_small_v2`, with the release's three-digit names (`001_O.png`, `001_F.png`). The 200 pairs are divided 40/160. Cases sharing an original or an identically encoded postprocessed original (archive CRC32 and size) are kept together under the smallest case ID. Validation has eight cases per transformation category according to the archive's `readme.txt`. No postprocessed images are baseline rows.
- **AutoSplice:** from the [publisher's release](https://github.com/shanface33/AutoSplice_Dataset), stage `Authentic/<id>.jpg` and `Forged_JPEG75/<id>_<edit>.jpg`, preserving basenames. Do not mix JPEG-90 or JPEG-100 into this inventory. The annotation for each such edit is `Mask/<id>_mask.png`; if valid for staging, use `masks/<id>_<edit>.png`. The 70/15/15 split is by source family, not by file count: rank the 2,273 source IDs by SHA-256 of ASCII `autosplice/<id>` and take 1,591 / 341 / 341 families. This is the project's split, not the paper's fine-tuning split.
- **CocoGlide:** external test only. Use the [publisher's archive](https://www.grip.unina.it/download/prog/TruFor/CocoGlide.zip) and [TruFor test lists](https://github.com/grip-unina/TruFor/tree/ae54475df6f41a491d7615100feb19263dec13f7/test_docker/data_test). Under `data/raw/test/cocoglide/`, stage `real/<prompt>_<id>.png` in `authentic/` and `fake/glide_inpainting_val2017_<id>_up.png` in `manipulated/`. Stage the corresponding `mask/<prompt>_<id>_mask.png` as `masks/glide_inpainting_val2017_<id>_up.png` if it meets the mask requirements above. Preserve spaces in prompts. Each of the 512 source IDs has one real image and one edit. Freeze the model and thresholds on AutoSplice before running `aletheia-benchmark --dataset cocoglide --data-root data/raw/test`; report CocoGlide separately.
- **Columbia:** excluded from this benchmark. Grouping the original crops by capture and linking the splices to their two sources leaves all 180 splices in one connected group. Splitting the full corpus 20/80 with both classes on both sides would reuse source imagery.

For AutoSplice, `python -m aletheia.datasets.stage_autosplice --source /content/AutoSplice --output-root /content/autosplice-split` stages the frozen manifest from the extracted archive and verifies the resulting loader IDs. It requires a mask for each edit in the published release and keeps all source files unchanged. For trainer compatibility the generated validation root is `/content/autosplice-split/val` rather than `validation`.

## Select the data root

`create_dataset("casia2", Path("configs/datasets.yaml"))` resolves `data_root` relative to the **config file's directory**, unless it is absolute. Each `datasets.<id>.directory` is a relative child of that root. `create_dataset("casia2", config_path, data_root=Path("alternate"))` instead reads `alternate/casia2/` relative to the **working directory** (or use an absolute override). Do not pass the final `casia2/` directory as the root override.
