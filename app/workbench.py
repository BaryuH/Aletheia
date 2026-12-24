"""Local inference with original image bytes and the frozen AutoSplice reference."""

import hashlib
import json
import os
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from struct import error as StructError

from PIL import Image

from aletheia.analyzers.ai_deep import AIDeepAnalyzer
from aletheia.analyzers.copymove_noise import CopyMoveNoiseAnalyzer
from aletheia.analyzers.jpeg_struct import JpegStructAnalyzer
from aletheia.core.io import decode_image
from aletheia.core.schema import ForensicResult, LoadedImage
from aletheia.fusion import fuse

ROOT = Path(__file__).resolve().parents[1]
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_DEMO_PIXELS = 1_000_000
MAX_DEMO_SIDE = 2048


def _reference(filename: str) -> dict:
    path = ROOT / "docs" / "fusion-e009" / filename
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Không đọc được tệp tham chiếu e009 {filename}: {exc}") from exc


def load_ai() -> AIDeepAnalyzer | None:
    """Only absence of the optional default checkpoint permits classical-only mode."""
    configured = os.environ.get("ALETHEIA_AI_CHECKPOINT")
    path = (Path(configured) if configured is not None
            else ROOT / "outputs/ai-deep-weights/rgb-srm-256-e009.pt")
    try:
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    except FileNotFoundError as exc:
        if configured is None:
            return None
        raise ValueError(f"Không tìm thấy checkpoint đã cấu hình: {path}") from exc
    except OSError as exc:
        raise ValueError(f"Không đọc được checkpoint {path}: {exc}") from exc

    if digest.hexdigest() != _reference("provenance.json").get("checkpoint_sha256"):
        raise ValueError("SHA-256 của checkpoint không khớp với bản e009 đã khóa.")
    try:
        return AIDeepAnalyzer.from_checkpoint(path, device="cpu")
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        raise ValueError(f"Không nạp được AI e009 trên CPU (cần PyTorch): {exc}") from exc


def _decode(raw: bytes) -> LoadedImage:
    if not isinstance(raw, bytes) or not raw:
        raise ValueError("Chưa có dữ liệu ảnh JPEG/PNG.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError(f"Tệp vượt giới hạn {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB.")
    try:
        with BytesIO(raw) as buffer, Image.open(buffer, formats=("JPEG", "PNG")) as source:
            if source.format not in ("JPEG", "PNG") or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Chỉ nhận ảnh JPEG/PNG có một khung hình.")
            if max(source.size) > MAX_DEMO_SIDE:
                raise ValueError(f"Cạnh ảnh vượt giới hạn {MAX_DEMO_SIDE} pixel.")
            if source.width * source.height > MAX_DEMO_PIXELS:
                raise ValueError(f"Ảnh vượt giới hạn {MAX_DEMO_PIXELS:,} pixel.")
            # Pillow verifies PNG data CRCs, but stops before the final chunk's CRC.
            if source.format == "PNG" and not raw.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                raise ValueError("Ảnh PNG bị hỏng: thiếu đoạn kết IEND hợp lệ.")
            source.verify()
        return decode_image(raw)
    except (OSError, SyntaxError, StructError, Image.DecompressionBombError) as exc:
        raise ValueError("Không đọc được ảnh: tệp JPEG/PNG bị hỏng hoặc sai định dạng.") from exc


def inspect_image(
    raw: bytes, ai: AIDeepAnalyzer | None, on_step: Callable[[str], None] | None = None,
) -> tuple[LoadedImage, dict[str, ForensicResult], ForensicResult, float]:
    """Score in stored orientation; an unavailable AI abstains, never votes zero.

    on_step announces analyzers and the individual copy/noise methods as they start.
    """
    image = _decode(raw)
    mode = "without_ai" if ai is None else "with_ai"
    threshold = _reference("locks.json")["autosplice"][mode]["threshold"]
    results = {}
    copy_move = CopyMoveNoiseAnalyzer(on_method=on_step)
    for analyzer in (JpegStructAnalyzer(), copy_move, AIDeepAnalyzer() if ai is None else ai):
        if on_step is not None:
            on_step(analyzer.name)
        results[analyzer.name] = analyzer.analyze(image)
    return image, results, fuse(results), threshold
