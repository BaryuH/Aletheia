"""Binary metrics. Positive = manipulated; decision threshold is inclusive."""

from math import sqrt

import numpy as np
from numpy.typing import ArrayLike

from .schema import _in_range


def _inputs(truth: ArrayLike, prediction: ArrayLike, ndim: int, threshold: float):
    _in_range(threshold, "threshold")
    y, p = np.asarray(truth), np.asarray(prediction)
    if y.ndim != ndim or y.shape != p.shape:
        raise ValueError(f"expected matching {ndim}-dimensional arrays")
    if y.dtype.kind not in 'biuf' or not np.all((y == 0) | (y == 1)):
        raise ValueError("ground truth must contain binary labels")
    if p.dtype.kind not in 'biuf' or (p.size and not (0 <= p.min() and p.max() <= 1)):
        raise ValueError("predictions must contain finite values in [0, 1]")
    return y.astype(bool, copy=False), p


def _counts(y, p, threshold):
    pred = p >= threshold
    tp = int(np.count_nonzero(pred & y))
    fp = int(np.count_nonzero(pred)) - tp
    fn = int(np.count_nonzero(y)) - tp
    return tp, fp, fn, y.size - tp - fp - fn


def image_metrics(labels: ArrayLike, scores: ArrayLike, threshold: float = 0.5) -> dict[str, float | None]:
    """AUC = P(positive outscores negative) + half of ties. Undefined AUC -> None."""
    y, p = _inputs(labels, scores, 1, threshold)
    if not y.size:
        return dict(auc=None, f1=None, accuracy=None)
    tp, fp, fn, tn = _counts(y, p, threshold)
    positives, negatives = tp + fn, fp + tn
    auc = None
    if positives and negatives:
        # Count negatives strictly below / tied with each positive score.
        negative_scores = np.sort(p[~y])
        positive_scores = p[y]
        left = negative_scores.searchsorted(positive_scores, side="left")
        right = negative_scores.searchsorted(positive_scores, side="right")
        auc = float((left.mean() + right.mean()) / (2 * negatives))
    denominator = 2 * tp + fp + fn
    return dict(auc=auc, f1=2 * tp / denominator if denominator else 0.0,
                accuracy=(tp + tn) / y.size)


def pixel_metrics(truth: ArrayLike, prediction: ArrayLike, threshold: float = 0.5) -> dict[str, float]:
    """All-background agreement gets IoU/F1=1; a constant marginal gives MCC=0."""
    y, p = _inputs(truth, prediction, 2, threshold)
    if not y.size:
        raise ValueError("mask dimensions must be nonzero")
    tp, fp, fn, tn = _counts(y, p, threshold)
    union = tp + fp + fn
    product = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    return dict(iou=tp / union if union else 1.0,
                f1=2 * tp / (tp + union) if union else 1.0,
                mcc=(tp * tn - fp * fn) / sqrt(product) if product else 0.0)
