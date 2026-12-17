"""Evidence fusion interface (member 4)."""

from aletheia.core.schema import ForensicResult


def fuse(results: dict[str, ForensicResult]) -> ForensicResult:
    """Return a fusion abstention until an evidence combination rule is implemented."""
    return ForensicResult(analyzer="fusion", score=None, details={"status": "not_implemented"})
