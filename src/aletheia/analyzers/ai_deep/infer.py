"""Run AI-deep inference on one local image using a trained checkpoint."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from aletheia.core.io import load_image

from .analyzer import AIDeepAnalyzer


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True, help="image to inspect")
    parser.add_argument("--checkpoint", type=Path, required=True, help="trained AI-deep checkpoint (.pt)")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/ai-deep-inference"),
                        help="directory for heatmap.npy, heatmap.png and mask.png")
    args = parser.parse_args(argv)

    names = ("heatmap.npy", "heatmap.png", "mask.png")
    heatmap_file, preview_file, mask_file = names
    try:
        output = args.output_dir.resolve()
        inputs = {args.image.resolve(), args.checkpoint.resolve()}
        for name in names:
            destination = output / name
            if destination.resolve() in inputs or destination.is_dir():
                raise ValueError(f"cannot replace {destination}")

        analyzer = AIDeepAnalyzer.from_checkpoint(args.checkpoint, device=args.device)
        result = analyzer.analyze(load_image(args.image))
        score, heatmap = result.score, result.heatmap
        if score is None or heatmap is None:
            raise ValueError("checkpoint did not produce an image score and heatmap")

        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output) as temporary:
            staging = Path(temporary)
            np.save(staging / heatmap_file, heatmap, allow_pickle=False)
            Image.fromarray(np.rint(heatmap * 255).astype(np.uint8)).save(staging / preview_file)
            mask = (heatmap >= analyzer.pixel_threshold).astype(np.uint8) * 255
            Image.fromarray(mask).save(staging / mask_file)
            for name in names:
                (staging / name).replace(output / name)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"ai-deep inference: {exc}\n")

    label = "manipulated" if score >= analyzer.image_threshold else "authentic"
    print(f"{analyzer.variant}: {label} (score={score:.4f}, threshold={analyzer.image_threshold:.4f})")
    print(f"Predictions: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
