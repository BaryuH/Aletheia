"""Forensic report export interface (member 4)."""

from pathlib import Path

from aletheia.core.schema import ForensicResult, ImageSample


def generate_pdf_report(
    sample: ImageSample, results: dict[str, ForensicResult], output_path: Path
) -> None:
    """Write a report for one sample. The unimplemented exporter writes no file."""
    raise NotImplementedError("PDF report generation is not implemented")
