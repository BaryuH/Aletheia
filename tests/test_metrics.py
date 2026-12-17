import numpy as np
import pytest

from aletheia.core.metrics import image_metrics, pixel_metrics


def test_background_agreement_is_not_missing_mask():
    bg = np.zeros((2, 2), dtype=bool)
    assert pixel_metrics(bg, bg) == dict(iou=1, f1=1, mcc=0)
    assert pixel_metrics(bg, [[0, 1], [0, 0]]) == dict(iou=0, f1=0, mcc=0)


def test_partial_overlap_and_inclusive_threshold():
    result = pixel_metrics([[1, 1], [0, 0]], [[0.5, 0.4], [0.6, 0.1]])
    assert result == pytest.approx(dict(iou=1/3, f1=1/2, mcc=0))
    assert pixel_metrics([[1, 0]], [[0, 1]])['mcc'] == -1


@pytest.mark.parametrize(('labels', 'scores', 'auc'), [
    ([0, 1], [0, 1], 1), ([0, 1], [1, 0], 0), ([1, 0], [0.5, 0.5], 0.5),
    ([0, 1, 0, 1], [0.5, 0.5, 0, 1], 0.875), ([1], [0.4], None), ([0], [0.1], None),
])
def test_image_auc(labels, scores, auc):
    assert image_metrics(labels, scores)['auc'] == auc


def test_image_decisions_and_missing_observations():
    assert image_metrics([], []) == dict(auc=None, f1=None, accuracy=None)
    assert image_metrics([0], [0]) == dict(auc=None, f1=0, accuracy=1)
    assert image_metrics([1, 1, 0], [0.5, 0.1, 0.9]) == pytest.approx(dict(auc=0, f1=0.5, accuracy=1/3))


@pytest.mark.parametrize(('truth', 'pred'), [([[0]], [[float('nan')]]), ([[0]], [[-1]]),
    ([[1, 1]], [[1], [1]]), ([[2]], [[1]]), (np.empty((1, 0)), np.empty((1, 0)))])
def test_invalid_metric_inputs(truth, pred):
    with pytest.raises(ValueError):
        pixel_metrics(truth, pred)
