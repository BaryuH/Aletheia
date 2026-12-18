"""JPEG bitstream and compression evidence (member 1).

Flow: original bytes -> structure (bitstream.py, exif.py) -> luminance -> ELA, Ghost,
double quantization -> one ForensicResult. Without a JPEG bitstream there is no
compression history to read, so the analyzer abstains instead of guessing.
"""

import numpy as np

from aletheia.core.base import BaseForensicAnalyzer
from aletheia.core.io import LoadedImage
from aletheia.core.schema import ForensicResult

from .bitstream import APP1, DQT, SOF, estimate_quality, is_jpeg, parse_dqt, parse_sof, read_segments
from .dct import N, to_luma
from .double_quant import double_quant
from .ela import ela
from .exif import parse_exif
from .ghost import ghost
from .maps import to_pixels

METHODS = ("ela", "ghost", "double_quant")


def read_structure(raw: bytes) -> dict:
    tables, frame, exif = {}, None, {}
    for segment in read_segments(raw):
        if segment.marker == DQT:
            tables |= parse_dqt(segment.payload)
        elif segment.marker in SOF and frame is None:
            frame = parse_sof(segment)
        elif segment.marker == APP1 and not exif:
            exif = parse_exif(segment.payload)
    if frame is None or frame.components[0].table_id not in tables:
        raise ValueError("missing frame header or luminance table")
    return {"table": tables[frame.components[0].table_id], "frame": frame, "exif": exif}


class JpegStructAnalyzer(BaseForensicAnalyzer):
    name = "jpeg_struct"

    def __init__(self, methods: tuple[str, ...] = METHODS, name: str | None = None):
        unknown = set(methods) - set(METHODS)
        if not methods or unknown:
            raise ValueError(f"choose methods from {METHODS}")
        self.methods = tuple(methods)
        if name:
            self.name = name  # e.g. "jpeg_ela", to benchmark one method on its own

    def _abstain(self, status: str, **details) -> ForensicResult:
        return ForensicResult(analyzer=self.name, score=None, details={"status": status, **details})

    def analyze(self, image: LoadedImage) -> ForensicResult:
        if not is_jpeg(image.raw_bytes):
            return self._abstain("no_jpeg_bitstream")
        try:
            structure = read_structure(image.raw_bytes)
        except ValueError as exc:
            return self._abstain("unreadable_jpeg", error=str(exc))
        shape = image.rgb.shape[:2]
        if min(shape) < 4 * N:
            return self._abstain("too_small")
        table = structure["table"]
        quality, fit = estimate_quality(table)
        details = {
            "status": "ok", "methods": list(self.methods),
            "estimated_quality": quality, "standard_table": fit == 0,
            "progressive": structure["frame"].progressive, "exif": structure["exif"],
        }
        luma = to_luma(image.rgb)
        runs = {
            "ela": lambda: ela(luma),
            # Same path for standard and custom tables: on CASIA v2.0 every tampered JPEG has a
            # custom table, so branching on the table type would leak the label into the score.
            "ghost": lambda: ghost(luma, quality),
            "double_quant": lambda: double_quant(luma, table),
        }
        scores, maps = [], []
        for method in self.methods:
            evidence = runs[method]()
            details[method] = {"score": evidence.score, **evidence.details}
            if evidence.score is not None:
                scores.append(evidence.score)
                maps.append(evidence.block_map)
        if "double_quant" in details:
            # Recompression is reported as context; it alone does not raise the score.
            details["recompressed"] = details["double_quant"].get("double_compressed", False)
        if not scores:
            return ForensicResult(analyzer=self.name, score=None, details={**details, "status": "no_evidence"})
        heatmap = to_pixels(np.mean(maps, axis=0), shape)
        return ForensicResult(analyzer=self.name, score=float(np.mean(scores)), heatmap=heatmap, details=details)
