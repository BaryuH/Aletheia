"""Built-in analyzer factories. Discovery does not construct models or load weights."""

from aletheia.core.base import BaseForensicAnalyzer

from .ai_deep import AIDeepAnalyzer
from .copymove_noise import CopyMoveNoiseAnalyzer
from .jpeg_struct import JpegStructAnalyzer

_ANALYZERS: dict[str, type[BaseForensicAnalyzer]] = {
    analyzer.name: analyzer for analyzer in (AIDeepAnalyzer, CopyMoveNoiseAnalyzer, JpegStructAnalyzer)
}


def list_analyzers() -> tuple[str, ...]:
    """Return the registered identifiers accepted by create_analyzer."""
    return tuple(_ANALYZERS)


def create_analyzer(name: str) -> BaseForensicAnalyzer:
    """Create an independent instance, or raise ValueError for an unknown identifier."""
    try:
        factory = _ANALYZERS[name]
    except KeyError:
        raise ValueError(f"Unknown analyzer {name!r}; choose from {', '.join(_ANALYZERS)}") from None
    return factory()
