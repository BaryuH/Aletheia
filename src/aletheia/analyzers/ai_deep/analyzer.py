"""Frequency and learned segmentation evidence (member 3)."""

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult


class AIDeepAnalyzer(BaseForensicAnalyzer):
    name = "ai_deep"

    def analyze(self, image: LoadedImage) -> ForensicResult:
        return ForensicResult(analyzer=self.name, score=None, details={"status": "not_implemented"})
