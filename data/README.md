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
- **AutoSplice / CocoGlide:** Use loader ID `autosplice` for either corpus, but stage each in its own root and record which corpus and split you used. Use the release metadata to place real sources in `authentic/`, edited images in `manipulated/`, and aligned region annotations in `masks/`. If multiple edited images share a basename, assign stable unique names (e.g. `<source>__<edit-id>.jpg`) and use the same stems for their masks. Do not classify every file in a downloaded archive by extension alone.

## Pairing, validation and reproducibility

Image folders are flat. Create **both** class directories even for a single-class split; at least one image is required. Authentic images are label `0`, manipulated images label `1`. Supported image suffixes: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.tif`, `.tiff`, `.pgm`, `.ppm` (case-insensitive). Stage only the intended files in these folders; dot-prefixed entries are ignored. Visible nested directories, readmes, variant files in CoMoFoD, etc. do not belong there.

Masks are optional **per image**; leave an unavailable annotation absent. A missing mask is not a black mask. Use a single-channel lossless grayscale `.png`, `.bmp`, `.tif`, `.tiff` or `.pgm` in the image's **stored orientation and dimensions**, not its EXIF display orientation. Zero means background; nonzero means edited. For a published RGB or paletted region annotation, use the publisher's class legend to explicitly map edited-region colors/indices to `255` and background to `0`, and export the result as a grayscale (not palette) image without resizing. Do not blindly convert colors to luminance or count colored outlines, watermarks or legends as edits. If a reliable region mask cannot be derived, leave it absent.

Matching uses the complete filename stem (case-insensitive) within a class, or the complete CoMoFoD case identifier. Two files in the same class with the same stem, multiple mask candidates, unmatched masks or incomplete CoMoFoD pairs are errors. The same stem in both class folders is allowed; the mask is assigned only to the manipulated image.

Iteration checks filenames and associations before yielding samples; no pixels or raw image bytes are read by the loader. Folder datasets emit authentic then manipulated images sorted by case-folded stem. CoMoFoD sorts by case-folded case identifier and emits original then forged. Sample IDs are `<dataset-id>/<path-relative-to-dataset-directory>` with `/` separators; they do not depend on the machine's absolute paths. Keep a local provenance record of the source release, split, renames and any mask conversions **outside** the staging folders.

## Select the data root

`create_dataset("casia2", Path("configs/datasets.yaml"))` resolves `data_root` relative to the **config file's directory**, unless it is absolute. Each `datasets.<id>.directory` is a relative child of that root. `create_dataset("casia2", config_path, data_root=Path("alternate"))` instead reads `alternate/casia2/` relative to the **working directory** (or use an absolute override). Do not pass the final `casia2/` directory as the root override. To use CocoGlide, for example, override the parent to one containing its own `autosplice/` tree, or use a separate config mapping `autosplice.directory` to `cocoglide`.
