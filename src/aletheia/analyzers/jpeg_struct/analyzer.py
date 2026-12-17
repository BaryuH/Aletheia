"""JPEG bitstream and compression evidence (member 1)."""

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult


class JpegStructAnalyzer(BaseForensicAnalyzer):
    name = "jpeg_struct"

    def analyze(self, image: LoadedImage) -> ForensicResult:
        return ForensicResult(analyzer=self.name, score=None, details={"status": "not_implemented"})
