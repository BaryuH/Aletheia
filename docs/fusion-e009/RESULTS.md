# Fusion test — RGB+SRM epoch 9

Baseline = `none`; fixed mean, image-level only. Screen recapture is simulated. Thresholds and coverage: [locks](locks.json), [baseline](baseline.csv), [robustness](robustness.csv).

| Dataset | Baseline two-module AUC / F1 | Baseline three-module AUC / F1 | Lowest three-module AUC after change (profile) |
|---|---:|---:|---|
| casia2 | 0.532 / 0.329 | 0.594 / 0.330 | 0.588 (social_resize) |
| autosplice | 0.542 / 0.758 | 0.659 / 0.785 | 0.551 (social_resize) |
| comofod | 0.684 / 0.762 | 0.709 / 0.741 | 0.651 (blur) |
| cocoglide | 0.516 / 0.514 | 0.539 / 0.544 | 0.504 (blur) |

Fusion does not produce pixel maps. Scores are not external-test evidence for selecting epoch 9 on CocoGlide. CASIA/CoMoFoD tests have been inspected in prior work. Non-recompression profiles re-encode JPEG inputs at Q95; changes are not attributable to the pixel operation alone.
