"""Train an RGB, SRM or RGB+SRM segmenter on staged AutoSplice train/validation splits."""

import argparse
import json
from math import isfinite
from pathlib import Path
from random import Random
from uuid import uuid4

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F
from torch.utils.data import DataLoader, Dataset

from aletheia.core.io import load_image, load_mask
from aletheia.core.schema import ImageSample
from aletheia.datasets import create_dataset

from .model import (
    CHECKPOINT_FORMAT,
    VARIANTS,
    SegmentationModel,
    image_scores,
    normalize_rgb,
    prepare_rgb,
    resolve_device,
)

_PIXEL_THRESHOLDS = tuple(i / 10 for i in range(1, 10))
_HIGH_FREQUENCY_RADIUS = 0.25


class _SegmentationDataset(Dataset):
    def __init__(self, root: Path, config: Path, image_size: int, limit: int | None, seed: int):
        self.image_size = image_size
        by_label: dict[int, list[ImageSample]] = {0: [], 1: []}
        self.skipped = 0
        for sample in create_dataset("autosplice", config, data_root=root):
            if sample.label == 0:
                by_label[0].append(sample)
            elif sample.label == 1 and sample.mask_path is not None:
                by_label[1].append(sample)
            else:
                self.skipped += 1
        if not all(by_label.values()):
            raise ValueError(f"{root}: need authentic images and edited images with masks")
        if limit is not None:
            rng = Random(seed)
            by_label = {label: rng.sample(items, min(limit, len(items)))
                        for label, items in by_label.items()}
        self.samples = by_label[0] + by_label[1]
        self.counts = {label: len(items) for label, items in by_label.items()}

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor, int]:
        sample = self.samples[index]
        rgb = load_image(sample.path).rgb
        x = prepare_rgb(rgb, self.image_size)
        size = (self.image_size, self.image_size)
        if sample.mask_path is None:
            return x, torch.zeros((1, *size), dtype=torch.bool), 0
        mask = load_mask(sample.mask_path, rgb.shape[:2])
        target = Image.fromarray(mask).resize(size, Image.Resampling.NEAREST)
        return x, torch.from_numpy(np.array(target, dtype=np.bool_)).unsqueeze(0), 1


def _loss(logits: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    prob = logits.sigmoid().flatten(1)
    truth = target.flatten(1)
    mass = truth.sum(1)
    foreground = mass > 0
    dice = (2 * (prob * truth).sum(1) + 1) / (prob.sum(1) + mass + 1)
    foreground_loss = ((1 - dice) * foreground).sum() / foreground.sum().clamp_min(1)
    return F.binary_cross_entropy_with_logits(logits, target) + foreground_loss


def _train_epoch(model: SegmentationModel, loader: DataLoader, optimizer: torch.optim.Optimizer,
                 device: torch.device) -> float:
    model.train()
    total = torch.zeros((), device=device)
    for rgb, target, _ in loader:
        truth = target.to(device=device, dtype=torch.float32, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        loss = _loss(model(normalize_rgb(rgb, device)), truth)
        loss.backward()
        optimizer.step()
        total += loss.detach() * rgb.shape[0]
    return total.item() / len(loader.dataset)


def _calibrate_image_threshold(scores: torch.Tensor, edited: torch.Tensor) -> tuple[float, float]:
    values = scores.cpu().numpy()
    if not np.isfinite(values).all():
        raise FloatingPointError("non-finite validation image scores")
    order = np.argsort(values)[::-1]
    thresholds = values[order]
    # At score >= threshold a tie group must be included in full.
    group_ends = np.flatnonzero(np.r_[thresholds[:-1] != thresholds[1:], True])
    true_positives = edited.cpu().numpy()[order].cumsum()
    edited_count = int(true_positives[-1])
    authentic_count = len(values) - edited_count
    tp = true_positives[group_ends]
    fp = group_ends + 1 - tp
    # Maximize TPR - FPR with exact integer comparisons. Prefer fewer positives on ties.
    gains = tp * authentic_count - fp * edited_count
    best = int(gains.argmax())
    gain = int(gains[best])
    if gain == 0 and thresholds[0] < 1:
        # Include the all-negative decision when it can be achieved with a legal threshold.
        return 1.0, 0.5
    end = group_ends[best]
    # Leave a margin to the observed scores when deploying with a different batch size.
    threshold = (float(thresholds[end]) + float(thresholds[end + 1])) / 2 if end + 1 < len(values) else 0.0
    return threshold, 0.5 + gain / (2 * authentic_count * edited_count)


def _high_frequency_mask(size: int, device: torch.device) -> torch.Tensor:
    fy = torch.fft.fftfreq(size, device=device)
    fx = torch.fft.rfftfreq(size, device=device)
    return fy[:, None].square() + fx.square() >= _HIGH_FREQUENCY_RADIUS**2


def _high_frequency_fractions(rgb: torch.Tensor, high_frequencies: torch.Tensor) -> torch.Tensor:
    # The per-channel offset only changes DC and makes constant channels exactly zero.
    spectrum = torch.fft.rfft2(rgb - rgb[..., :1, :1])
    power = spectrum.real.square().addcmul_(spectrum.imag, spectrum.imag)
    # The even image size leaves DC/Nyquist columns unpaired; restore other mirrored bins.
    power[..., 1:-1].mul_(2)
    power[..., 0, 0] = 0
    non_dc = power.sum(dim=(1, 2, 3))
    high = power.mul_(high_frequencies).sum(dim=(1, 2, 3))
    return high / non_dc.clamp_min(torch.finfo(non_dc.dtype).tiny)


@torch.inference_mode()
def _validate(model: SegmentationModel, loader: DataLoader, device: torch.device,
              *, measure_fft: bool) -> tuple[dict[str, float], dict[str, float] | None]:
    model.eval()
    totals = torch.zeros((len(_PIXEL_THRESHOLDS), 2), device=device)
    fft = (torch.zeros(2, device=device),
           _high_frequency_mask(loader.dataset.image_size, device)) if measure_fft else None
    scores = []
    edited_labels = []
    for rgb, target, labels in loader:
        truth = target.to(device, non_blocking=True).flatten(1)
        authentic = labels.to(device, non_blocking=True) == 0
        edited = ~authentic
        rgb = normalize_rgb(rgb, device)
        heatmaps = model(rgb).sigmoid()
        scores.append(image_scores(heatmaps))
        edited_labels.append(edited)
        if fft is not None:
            fft_totals, high_frequencies = fft
            fractions = _high_frequency_fractions(rgb, high_frequencies)
            fft_totals[0] += (fractions * authentic).sum()
            fft_totals[1] += (fractions * edited).sum()
        probabilities = heatmaps.flatten(1)
        actual_area = truth.sum(1)
        for threshold, row in zip(_PIXEL_THRESHOLDS, totals, strict=True):
            predicted = probabilities >= threshold
            predicted_area = predicted.sum(1)
            intersection = (truth & predicted).sum(1)
            union = actual_area + predicted_area - intersection
            iou = (intersection + (union == 0)) / union.clamp_min(1)
            row[0] += (iou * edited).sum()
            row[1] += (predicted_area * authentic).sum() / truth.shape[1]
    authentic_count, edited_count = (loader.dataset.counts[i] for i in (0, 1))
    candidates = []
    for threshold, (iou_sum, fpr_sum) in zip(_PIXEL_THRESHOLDS, totals.tolist(), strict=True):
        iou = iou_sum / edited_count
        fpr = fpr_sum / authentic_count
        candidates.append({"pixel_threshold": threshold, "edited_pixel_iou": iou,
                           "authentic_pixel_fpr": fpr, "selection_score": (iou + 1 - fpr) / 2})
    metrics = max(candidates, key=lambda item: (item["selection_score"], item["pixel_threshold"]))
    metrics["image_threshold"], metrics["image_balanced_accuracy"] = _calibrate_image_threshold(
        torch.cat(scores), torch.cat(edited_labels),
    )
    spectral = None
    if fft is not None:
        authentic_sum, edited_sum = fft[0].tolist()
        spectral = {"authentic": authentic_sum / authentic_count, "edited": edited_sum / edited_count}
    return metrics, spectral


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=VARIANTS, default="rgb")
    parser.add_argument("--split-root", type=Path, default=Path("data/raw/autosplice-split"))
    parser.add_argument("--dataset-config", type=Path, default=Path("configs/datasets.yaml"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/ai-deep"))
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--image-size", type=int, default=128)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limit-per-class", type=int, help="smoke run: limit each class in each split")
    args = parser.parse_args()
    if args.image_size < 16 or args.image_size % 4:
        parser.error("--image-size must be divisible by 4 and at least 16")
    if min(args.epochs, args.batch_size, args.cpu_threads) < 1 or args.workers < 0:
        parser.error("epochs, batch size and CPU threads must be positive; workers cannot be negative")
    if not isfinite(args.learning_rate) or args.learning_rate <= 0:
        parser.error("--learning-rate must be finite and positive")
    if args.limit_per_class is not None and args.limit_per_class < 1:
        parser.error("--limit-per-class must be positive")

    try:
        device = resolve_device(args.device)
    except ValueError as exc:
        parser.error(str(exc))
    torch.set_num_threads(args.cpu_threads)
    torch.manual_seed(args.seed)

    datasets = {split: _SegmentationDataset(args.split_root / split, args.dataset_config,
                                           args.image_size, args.limit_per_class, args.seed)
                for split in ("train", "val")}
    for split, dataset in datasets.items():
        print(f"{split}: {dataset.counts[0]} authentic, {dataset.counts[1]} edited; skipped={dataset.skipped}",
              flush=True)
    loaders = {split: DataLoader(dataset, batch_size=args.batch_size, shuffle=split == "train",
                                 num_workers=args.workers, persistent_workers=args.workers > 0,
                                 pin_memory=device.type == "cuda",
                                 generator=torch.Generator().manual_seed(args.seed))
               for split, dataset in datasets.items()}

    run_dir = args.output_dir / uuid4().hex
    run_dir.mkdir(parents=True)
    model = SegmentationModel(args.variant).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.learning_rate)
    history = []
    best = None
    validation_fft = None
    for epoch in range(1, args.epochs + 1):
        loss = _train_epoch(model, loaders["train"], optimizer, device)
        validation, spectral = _validate(model, loaders["val"], device, measure_fft=epoch == 1)
        if spectral is not None:
            validation_fft = spectral
        metrics = {"epoch": epoch, "train_loss": loss, **validation}
        if not all(map(isfinite, metrics.values())):
            raise FloatingPointError(f"non-finite metrics at epoch {epoch}")
        history.append(metrics)
        print(json.dumps(metrics), flush=True)
        if best is None or metrics["selection_score"] > best["selection_score"]:
            best = metrics
            torch.save({"format": CHECKPOINT_FORMAT, "variant": args.variant,
                        "image_size": args.image_size, "epoch": epoch,
                        "image_threshold": best["image_threshold"],
                        "pixel_threshold": best["pixel_threshold"],
                        "model_state_dict": model.state_dict()}, run_dir / "best.pt")

    report = {
        "settings": {key: str(value) if isinstance(value, Path) else value
                     for key, value in vars(args).items()},
        "variant": args.variant,
        "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "device": device.type,
        "torch": str(torch.__version__),
        "selection": "validation: maximize (edited macro pixel IoU + authentic pixel specificity) / 2",
        "image_calibration": (
            "validation: maximize balanced accuracy (edited recall + authentic specificity) / 2 "
            "using score >= image_threshold; prefer fewer positive predictions on ties"
        ),
        "validation_fft": {
            "metric": "mean_high_frequency_power_fraction",
            "radius_min_cycles_per_pixel": _HIGH_FREQUENCY_RADIUS,
            "definition": (
                "Per image on resized validation RGB, sum squared 2D FFT magnitudes over RGB "
                "channels at radial frequencies >= the cutoff, divided by total non-DC power; "
                "use 0 for images with no non-DC power. Average per class from the first pass only."
            ),
            "means": validation_fft,
        },
        "splits": {split: {"counts": dataset.counts, "skipped": dataset.skipped,
                           "sample_ids": [s.sample_id for s in dataset.samples]}
                   for split, dataset in datasets.items()},
        "best": best,
        "history": history,
    }
    (run_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Checkpoint: {run_dir / 'best.pt'}\nReport: {run_dir / 'report.json'}")


if __name__ == "__main__":
    main()
