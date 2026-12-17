"""Copy-move and sensor-noise evidence (member 2)."""

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult


class CopyMoveNoiseAnalyzer(BaseForensicAnalyzer):
    name = "copymove_noise"

    def analyze(self, image: LoadedImage) -> ForensicResult:
        return ForensicResult(analyzer=self.name, score=None, details={"status": "not_implemented"})
