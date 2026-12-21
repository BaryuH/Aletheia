"""Image-level fusion; a missing score is not evidence of authenticity."""

from collections.abc import Iterable

from aletheia.core.schema import ForensicResult


def mean_score(scores: Iterable[float | None]) -> tuple[float | None, int]:
    """Equal-weight mean of available analyzer scores and its denominator."""
    total = 0.0
    count = 0
    for score in scores:
        if score is not None:
            total += float(score)
            count += 1
    return (total / count if count else None), count


def fuse(results: dict[str, ForensicResult]) -> ForensicResult:
    """Combine scores from different analyzers for one image, not their heatmaps."""
    score, count = mean_score(result.score for result in results.values())
    return ForensicResult(analyzer="fusion", score=score, details={
        "status": "ok" if count else "no_scores", "contributors": count,
    })
