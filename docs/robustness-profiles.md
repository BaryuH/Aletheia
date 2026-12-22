# Image robustness profiles

Each profile is a separate comparison with `none`. Apply it once to the original image, not to the output of another profile. These are fixed benchmark recipes, not measurements of a specific camera, display, or social platform. They take only the source bytes and their decoded RGB pixels: the label, dataset, mask, file path, and analyzer scores do not select severity or parameters.

| Profile ID | Operation before output encoding |
| --- | --- |
| `none` | Return the original `LoadedImage`, including its exact encoded bytes. No conversion or re-encoding. |
| `jpeg_recompress` | Encode the decoded RGB raster as baseline JPEG at quality 75 with 4:2:0 chroma subsampling, even when the source is not JPEG. This is a first JPEG encoding for previously lossless pixels and another JPEG generation for JPEG inputs. |
| `social_resize` | Reduce each dimension to half its original value with Pillow Lanczos, then restore the original width and height with bicubic interpolation. This models detail lost during resizing, not a particular platform's codec. |
| `screen_recapture` | **Simulated screen recapture**: reduce each dimension to 4/5 with Lanczos, restore with bicubic, then apply Pillow Gaussian blur (radius 0.5 px). Map each channel value `v` to `round(255 * (v / 255)^0.95)`. On rows 0, 4, 8, …, multiply each resulting channel value by 0.96 and round again to simulate faint raster lines. No camera capture or perspective change. |
| `gaussian_noise` | Add independent zero-mean Gaussian noise with standard deviation 4 on the 0–255 RGB scale. Seed NumPy PCG64 with the first eight bytes of the source file's SHA-256 digest interpreted as an unsigned big-endian integer. Draw `float32` standard normals in height × width × channel order, scale, add, round to nearest (`rint`), clip to [0, 255] and cast to `uint8`. Files with identical pixels but different encoded bytes need not get the same noise. |
| `blur` | Pillow Gaussian blur, radius 1.0 px, applied to the RGB raster without resizing. |
| `color_jitter` | Pillow `ImageEnhance` brightness ×1.04, contrast ×1.06, then color (saturation) ×1.10, in that order. The factors are fixed, not sampled. |

Both resize recipes round the reduced width and height down independently, with a minimum of one pixel. All profiles retain the stored orientation, width and height. Interpolation can soften a boundary, but there is no crop, flip, rotation or warp requiring a new mask.

## What the analyzers receive

Changed profiles start from the loader's 8-bit RGB view. They produce a new in-memory file without writing to the staged source or copying its metadata. Each result contains both that file's encoded bytes and its corresponding RGB pixels. For JPEG output, the pixels are **decoded after encoding**; for lossless RGB PNG they equal the pre-encoding raster.

Except for `jpeg_recompress`, JPEG inputs (identified by their byte signature, not their filename) are saved once at quality 95 with 4:4:4 chroma sampling. Other inputs are saved once as RGB PNG. Thus a lossless input does not acquire a JPEG history under `blur`, for example, but its original file format and metadata need not survive. A non-JPEG input that was already lossy also follows the PNG rule; this adds no further codec loss and does not recover lost detail.

Only `none` preserves the original container evidence. In particular, JPEG-to-JPEG results reflect both the named pixel operation **and** a new compression generation with fresh quantization tables, sampling, and headers. Do not attribute a structural analyzer's score change solely to blur, noise, or resampling. For reproducible comparisons, retain the input digest, profile ID, code revision, and Pillow, NumPy and JPEG codec versions; deterministic settings do not promise bit-identical encodings across library builds.

## Four-corpus paired test

Completed epoch-9 experiment: [report in Vietnamese with figures and error cases](fusion-e009/RESULTS.md), [baseline metrics](fusion-e009/baseline.csv) and [robustness metrics](fusion-e009/robustness.csv). All 9,821 frozen image IDs were evaluated in all seven conditions. Dataset counts are not additive across conditions.

Run `python -m benchmarks.fusion_robustness --checkpoint <rgb-srm-256-e009.pt> --output-dir outputs/fusion-test-e009 --workers 6` in the project environment. Set `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1` and `OMP_NUM_THREADS=1` when using multiple CPU workers. This protocol takes publisher-file inventories under `outputs/{test,validation}-sources/`, original bytes under `data/raw/{test,validation}/` and CASIA/AutoSplice validation scores and locks under `outputs/fusion-validation-e009/`. It does not learn weights, train a checkpoint, or modify the originals.

Before opening test images, lock fusion cuts using original validation images only (maximize image-level F1, take the highest cut on a tie). CocoGlide inherits AutoSplice cutoffs. The AI-only row uses its embedded checkpoint threshold. A standalone detector lacking scorable validation evidence uses a **marked default**, not a validation-selected threshold. Retrospective limitations: prior runs examined CASIA/CoMoFoD test samples and epoch 9 was selected after observing CocoGlide.

`baseline.csv` compares three individual analyzers and both fixed means. `robustness.csv` gives the same metrics after each change, overall coverage and differences on IDs scorable in both conditions. Empty metrics are undefined, not zero; e.g., JPEG encoding a PNG can create first-time JPEG evidence, not an improvement on previously scorable PNGs. This comparison evaluates image scores, not segmentation. `scores.sqlite` keeps resumable per-image evidence, keyed by dataset, split, profile and ID; it contains scores and digests, not image files. On interruption rerun with the same code, data, locks and output folder. Only complete dataset/profile cells are published in the CSVs.
