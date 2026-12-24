"""Chuẩn bị tập dữ liệu CoMoFoD theo tệp phân chia CSV và chạy thực nghiệm các biến thể copymove_noise.

Cách dùng:
1) Chuẩn bị tệp CoMoFoD_small_v2 gốc theo đúng data/splits/comofod.csv (chép nguyên bản, không mã hóa lại):
   python -m aletheia.analyzers.copymove_noise.experiment \
       --stage-from /path/to/CoMoFoD_small_v2 \
       --manifest data/splits/comofod.csv \
       --stage-root data/raw

2) Chạy toàn bộ phương pháp trên tập validation (kiểm tra khớp 100% ID trong CSV) và xuất file YAML khóa ngưỡng:
   python -m aletheia.analyzers.copymove_noise.experiment \
       --dataset comofod --data-root data/raw/validation \
       --manifest data/splits/comofod.csv --split validation \
       --include-combined --select-thresholds --require-clean --output-dir outputs/validation

3) Chạy một biến thể đã khóa ngưỡng trên tập test (kiểm tra khớp ID CSV, không chỉnh ngưỡng trên test):
   python -m aletheia.analyzers.copymove_noise.experiment \
       --dataset comofod --data-root data/raw/test \
       --manifest data/splits/comofod.csv --split test \
       --variant cm_keypoint_ransac \
       --config outputs/validation/locked_configs/locked_cm_keypoint_ransac.yaml \
       --require-clean --output-dir outputs/test
"""

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import numpy as np
import yaml
from PIL import Image

from aletheia.core.base import BaseDataset, BaseForensicAnalyzer
from aletheia.core.io import LoadedImage, load_mask
from aletheia.core.metrics import image_metrics, pixel_metrics
from aletheia.datasets import create_dataset
from benchmarks.run_benchmark import REPORT_FORMAT, _save, _settings, evaluate

from .analyzer import METHODS, CopyMoveNoiseAnalyzer

VARIANTS: dict[str, tuple[str, ...]] = {
    "cm_block_dct": ("block_dct",),
    "cm_patchmatch": ("patchmatch",),
    "cm_keypoint_ransac": ("keypoint_ransac",),
    "cm_dwt_noise": ("dwt_noise",),
    "cm_cfa": ("cfa",),
    "copymove_noise": METHODS,
}
DEFAULT_VARIANTS = ("cm_block_dct", "cm_patchmatch", "cm_keypoint_ransac", "cm_dwt_noise", "cm_cfa")


def load_manifest_ids(manifest_path: Path, split: str) -> list[str]:
    """Đọc chính xác danh sách sample_id thuộc một tập ('train', 'validation', 'test') từ tệp CSV."""
    with manifest_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"sample_id", "split"}.issubset(reader.fieldnames):
            raise ValueError(f"{manifest_path}: expected columns 'sample_id' and 'split'")
        ids = [row["sample_id"].strip() for row in reader if row["split"].strip() == split]
    if not ids:
        raise ValueError(f"{manifest_path}: no rows found for split {split!r}")
    return ids


def verify_dataset_ids(dataset: BaseDataset, manifest_path: Path, split: str) -> list[str]:
    """Dừng ngay nếu danh sách ID đã chuẩn bị sai khác so với tệp phân chia CSV cố định."""
    expected = set(load_manifest_ids(manifest_path, split))
    actual_list = [sample.sample_id for sample in dataset]
    actual = set(actual_list)
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing or extra:
        parts = []
        if missing:
            parts.append(f"missing {len(missing)} IDs (e.g. {missing[:5]})")
        if extra:
            parts.append(f"unexpected {len(extra)} IDs (e.g. {extra[:5]})")
        raise ValueError(f"staged dataset does not match {manifest_path} [{split}]: {'; '.join(parts)}")
    return actual_list


def stage_comofod_from_manifest(source_dir: Path, manifest_path: Path, stage_root: Path) -> dict[str, int]:
    """Chép nguyên bản ảnh CoMoFoD _O/_F và mặt nạ _B tương ứng vào <stage_root>/<split>/comofod/ theo đúng CSV."""
    if not source_dir.is_dir():
        raise ValueError(f"source directory not found: {source_dir}")
    # Lập chỉ mục tên tệp không phân biệt hoa thường (duyệt đệ quy phòng trường hợp giải nén lồng thư mục).
    index: dict[str, Path] = {}
    for path in source_dir.rglob("*"):
        if path.is_file():
            key = path.name.casefold()
            if key not in index:
                index[key] = path

    counts: dict[str, int] = {}
    with manifest_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError(f"{manifest_path}: empty manifest")

    missing_files: list[str] = []
    for row in rows:
        sample_id = row["sample_id"].strip()
        split = row["split"].strip()
        dataset_name, _, rel_name = sample_id.partition("/")
        if dataset_name != "comofod" or not rel_name:
            raise ValueError(f"expected comofod/<file>, got {sample_id!r}")
        src = index.get(rel_name.casefold())
        if src is None:
            missing_files.append(rel_name)
            continue
        dst_dir = stage_root / split / "comofod"
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst_dir / rel_name)
        counts[split] = counts.get(split, 0) + 1

        # Chuẩn bị mặt nạ nhị phân _B đi kèm mỗi ảnh giả _F nếu có trong thư mục nguồn.
        # CoMoFoD_small_v2 lưu mặt nạ _B dạng RGB/RGBA (trắng=255 là vùng sửa, đen=0 là nền),
        # trong khi load_mask của Aletheia yêu cầu ảnh xám 1 kênh ("L").
        stem, sep, role = Path(rel_name).stem.rpartition("_")
        if sep and role.upper() == "F":
            for ext in (".png", ".bmp", ".tif", ".tiff", ".pgm"):
                mask_name = f"{stem}_B{ext}"
                mask_src = index.get(mask_name.casefold())
                if mask_src is not None:
                    mask_dst = dst_dir / mask_src.name
                    with Image.open(mask_src) as m_img:
                        if m_img.mode in ("1", "L", "I", "I;16", "I;16B", "I;16L"):
                            shutil.copy2(mask_src, mask_dst)
                        else:
                            rgb_arr = np.asarray(m_img.convert("RGB"))
                            binary = np.where(rgb_arr.max(axis=2) >= 128, 255, 0).astype(np.uint8)
                            Image.fromarray(binary, mode="L").save(mask_dst)
                            counts[f"{split}_masks_converted_to_L"] = counts.get(f"{split}_masks_converted_to_L", 0) + 1
                    counts[f"{split}_masks"] = counts.get(f"{split}_masks", 0) + 1
                    break

    if missing_files:
        raise ValueError(
            f"missing {len(missing_files)} files in {source_dir} required by {manifest_path}: "
            f"{missing_files[:8]}"
        )
    return counts


class Tracked(BaseDataset):
    """Lớp bọc dataset: duyệt mỗi mẫu thứ n và lưu mẫu hiện tại để các Recorder ghi nhận đúng sample_id."""

    def __init__(self, dataset: BaseDataset, every: int = 1):
        """Khởi tạo bộ bọc dataset với bước nhảy lấy mẫu `every`."""
        self.dataset = dataset
        self.every = every
        self.current = None
        self.samples = []

    def __iter__(self):
        """Duyệt từng mẫu theo bước `every`, cập nhật `self.current` và danh sách mẫu đã chạy."""
        self.samples = []
        for idx, sample in enumerate(self.dataset):
            if idx % self.every == 0:
                self.current = sample
                self.samples.append(sample)
                yield sample


class Recorder(BaseForensicAnalyzer):
    """Bọc CopyMoveNoiseAnalyzer để ghi chép chi tiết từng ảnh, xuất heatmap và gom dữ liệu chọn ngưỡng."""

    def __init__(
        self,
        inner: CopyMoveNoiseAnalyzer,
        tracked: Tracked,
        pixel_threshold: float,
        *,
        keep_for_tuning: bool = False,
        heatmap_dir: Path | None = None,
    ):
        """Khởi tạo Recorder gắn với bộ phân tích lõi, dataset Tracked và cấu hình ghi log/heatmap."""
        self.inner = inner
        self.tracked = tracked
        self.pixel_threshold = pixel_threshold
        self.keep_for_tuning = keep_for_tuning
        self.heatmap_dir = heatmap_dir
        self.name = inner.name
        self.rows: dict[str, dict] = {}
        self.tuning_labels: list[int] = []
        self.tuning_scores: list[float] = []
        self.tuning_pixel_pairs: list[tuple[np.ndarray, np.ndarray]] = []

    def analyze(self, image: LoadedImage):
        """Chạy phân tích ảnh, ghi nhận chỉ số riêng của từng thuật toán, tính metric mức pixel và lưu heatmap nếu cần."""
        result = self.inner.analyze(image)
        sample = self.tracked.current
        row: dict = {
            "score": result.score,
            "status": result.details.get("status"),
            "repetitive_suspected": result.details.get("repetitive_pattern_suspected"),
        }

        # Lưu thêm các thông số chẩn đoán đặc trưng của từng phương pháp nếu có trong kết quả.
        if "block_dct" in result.details:
            bd = result.details["block_dct"]
            row["dominant_pairs"] = bd.get("dominant_pairs")
            row["strong_shifts"] = bd.get("strong_shifts")
            row["repetitive_suspected"] = bd.get("repetitive_pattern_suspected")
        if "patchmatch" in result.details:
            pm = result.details["patchmatch"]
            row["matched_cells"] = pm.get("matched_cells")
            row["median_det_j"] = pm.get("median_det_j")
            row["repetitive_suspected"] = pm.get("repetitive_pattern_suspected")
        if "keypoint_ransac" in result.details:
            kp = result.details["keypoint_ransac"]
            row["keypoints"] = kp.get("keypoints")
            row["inliers"] = kp.get("total_inliers")
            if kp.get("repetitive_pattern_suspected") is not None:
                row["repetitive_suspected"] = kp.get("repetitive_pattern_suspected")
            transforms = kp.get("transforms") or []
            if transforms:
                row["angle_deg"] = transforms[0].get("angle_deg")
                row["scale"] = transforms[0].get("scale")
        if "dwt_noise" in result.details:
            row["median_sigma"] = result.details["dwt_noise"].get("median_sigma")
        if "cfa" in result.details:
            row["cfa_present"] = result.details["cfa"].get("cfa_present")
            row["cfa_strength"] = result.details["cfa"].get("global_cfa_strength")

        if self.keep_for_tuning and result.score is not None and sample.label is not None:
            self.tuning_labels.append(sample.label)
            self.tuning_scores.append(result.score)

        if result.heatmap is not None and self.heatmap_dir is not None:
            out_dir = self.heatmap_dir / self.name
            out_dir.mkdir(parents=True, exist_ok=True)
            safe_name = sample.sample_id.replace("/", "__") + ".png"
            Image.fromarray(np.rint(result.heatmap * 255.0).astype(np.uint8), mode="L").save(out_dir / safe_name)

        if result.heatmap is not None and sample.mask_path is not None:
            mask = load_mask(sample.mask_path, result.heatmap.shape)
            row.update(pixel_metrics(mask, result.heatmap, threshold=self.pixel_threshold))
            row["mask_fraction"] = float(mask.mean())
            row["heat_in"] = float(result.heatmap[mask].mean()) if mask.any() else None
            row["heat_out"] = float(result.heatmap[~mask].mean()) if (~mask).any() else None
            row["pixel_auc"] = image_metrics(mask.ravel(), result.heatmap.ravel())["auc"]
            if self.keep_for_tuning:
                self.tuning_pixel_pairs.append((mask, result.heatmap))

        self.rows[sample.sample_id] = row
        return result


def select_best_thresholds(recorder: Recorder) -> dict:
    """Tìm lưới ngưỡng tối ưu F1 (0.05..0.95) ở cả mức ảnh và mức pixel chỉ trên tập validation."""
    grid = [round(0.05 * i, 2) for i in range(1, 20)]
    best_img_t, best_img_f1 = None, -1.0
    if recorder.tuning_scores:
        for t in grid:
            f1 = image_metrics(recorder.tuning_labels, recorder.tuning_scores, threshold=t)["f1"]
            if f1 is not None and f1 > best_img_f1:
                best_img_f1 = f1
                best_img_t = t

    best_pix_t, best_pix_f1 = None, -1.0
    if recorder.tuning_pixel_pairs:
        for t in grid:
            f1s = [pixel_metrics(m, h, threshold=t)["f1"] for m, h in recorder.tuning_pixel_pairs]
            mean_f1 = float(np.mean(f1s))
            if mean_f1 > best_pix_f1:
                best_pix_f1 = mean_f1
                best_pix_t = t

    return {
        "image": best_img_t,
        "image_val_f1": round(best_img_f1, 4) if best_img_f1 >= 0 else None,
        "pixel": best_pix_t,
        "pixel_val_f1": round(best_pix_f1, 4) if best_pix_f1 >= 0 else None,
        "criterion": "max_f1_grid_0.05_0.95_on_validation",
    }


def _git(*args: str) -> str:
    """Chạy lệnh git tại thư mục mã nguồn để lấy thông tin commit/trạng thái; trả về 'unknown' nếu lỗi."""
    try:
        return subprocess.run(["git", *args], cwd=Path(__file__).resolve().parent,
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _revision() -> tuple[str, bool]:
    """Lấy mã commit HEAD hiện tại và cờ cho biết cây làm việc có thay đổi chưa commit hay không."""
    return _git("rev-parse", "HEAD"), bool(_git("status", "--porcelain"))


def _apply_lock(config_path: Path, effective: dict, *, variant: str, dataset: str,
                manifest_hash: str, revision: str, require_clean: bool) -> None:
    """Xác thực tệp YAML khóa ngưỡng từ validation trước khi cho phép chạy đánh giá trên tập test."""
    lock = yaml.safe_load(config_path.read_text(encoding="utf-8")).get("provenance")
    if not isinstance(lock, dict) or not lock.get("validation_run_id"):
        raise ValueError("test requires a config generated by --select-thresholds on validation")
    if (lock.get("variant"), lock.get("dataset"), lock.get("manifest_sha256")) != (variant, dataset, manifest_hash):
        raise ValueError("validation lock does not match variant, dataset or manifest; rerun validation")
    if require_clean and (lock.get("commit") != revision or lock.get("uncommitted_changes") is not False):
        raise ValueError("validation lock is not from the same clean commit; rerun validation")
    selection = lock.get("selected_thresholds")
    if not isinstance(selection, dict) or not {"image", "pixel"} <= selection.keys():
        raise ValueError("missing per-level selection in validation lock; rerun validation")
    for level in ("image", "pixel"):
        selected = selection[level]
        if effective[level] != (0.5 if selected is None else selected):
            raise ValueError(f"{level} threshold differs from the validation lock")
        effective[f"{level}_source"] = "default_no_evidence" if selected is None else "validation"
    effective["validation_run_id"] = lock["validation_run_id"]


def main(argv=None) -> int:
    """Điểm vào CLI điều phối việc chuẩn bị CoMoFoD, chạy benchmark validation/test và xuất báo cáo + YAML khóa ngưỡng."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage-from", type=Path, help="raw CoMoFoD folder to stage by --manifest")
    parser.add_argument("--stage-root", type=Path, default=Path("data/raw"), help="destination root for staging")
    parser.add_argument("--dataset", choices=("casia2", "columbia", "comofod", "autosplice", "cocoglide"))
    parser.add_argument("--data-root", type=Path, help="parent directory containing <dataset>/")
    parser.add_argument("--manifest", type=Path, help="frozen split CSV (e.g. data/splits/comofod.csv)")
    parser.add_argument("--split", choices=("train", "validation", "test"), help="manifest split to verify")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--dataset-config", type=Path, default=Path("configs/datasets.yaml"))
    parser.add_argument("--variant", choices=tuple(VARIANTS), help="run one method variant")
    parser.add_argument("--include-combined", action="store_true", help="also include combined copymove_noise")
    parser.add_argument("--require-clean", action="store_true",
                        help="require a clean checkout and a test lock from the same clean revision")
    parser.add_argument("--select-thresholds", action="store_true",
                        help="grid-search best F1 thresholds (only allowed with --split validation)")
    parser.add_argument("--save-heatmaps", action="store_true", help="save predicted PNG heatmaps in run folder")
    parser.add_argument("--every", type=int, default=1, help="evaluate every n-th sample (quick trial runs)")

    argv = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argv)

    if args.stage_from is not None:
        if args.manifest is None:
            parser.error("--stage-from requires --manifest")
        counts = stage_comofod_from_manifest(args.stage_from, args.manifest, args.stage_root)
        print(json.dumps({"staged": counts, "stage_root": str(args.stage_root.resolve())}, indent=2))
        return 0

    if not args.dataset or not args.data_root:
        parser.error("--dataset and --data-root are required unless --stage-from is used")
    if args.every < 1:
        parser.error("--every must be positive")
    if bool(args.manifest) != bool(args.split):
        parser.error("--manifest and --split must be passed together")
    if args.select_thresholds and args.split != "validation":
        parser.error("--select-thresholds is strictly restricted to --split validation")

    revision, dirty = _revision()
    if args.require_clean and (dirty or revision == "unknown"):
        parser.error("--require-clean needs a clean Git checkout; use a fresh clone for the published run")
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest() if args.manifest else None
    _, _, image_threshold, pixel_threshold = _settings(args.config)
    thresholds = {"image": image_threshold, "pixel": pixel_threshold}
    if args.split == "test":
        if not args.variant:
            parser.error("--split test requires --variant and its validation config")
        try:
            _apply_lock(args.config, thresholds, variant=args.variant, dataset=args.dataset,
                        manifest_hash=manifest_hash, revision=revision, require_clean=args.require_clean)
        except ValueError as exc:
            parser.error(str(exc))
    dataset = create_dataset(args.dataset, args.dataset_config, data_root=args.data_root)
    if args.manifest and args.split:
        if args.every != 1:
            parser.error("cannot verify full CSV manifest when --every > 1")
        verify_dataset_ids(dataset, args.manifest, args.split)

    tracked = Tracked(dataset, every=args.every)
    if args.variant is not None:
        variants = {args.variant: VARIANTS[args.variant]}
    else:
        names = list(DEFAULT_VARIANTS) + (["copymove_noise"] if args.include_combined else [])
        variants = {name: VARIANTS[name] for name in names}

    run_id = uuid4().hex
    folder = args.output_dir / f"copymove_noise_{args.dataset}_{run_id}"
    heatmap_dir = (folder / "heatmaps") if args.save_heatmaps else None

    recorders = [
        Recorder(
            CopyMoveNoiseAnalyzer(methods, name),
            tracked,
            pixel_threshold,
            keep_for_tuning=args.select_thresholds,
            heatmap_dir=heatmap_dir,
        )
        for name, methods in variants.items()
    ]

    started = datetime.now(timezone.utc)
    summary = evaluate(
        tracked, recorders, attack="none",
        image_threshold=image_threshold, pixel_threshold=pixel_threshold,
    )
    end_revision, end_dirty = _revision()
    dirty = dirty or end_dirty or end_revision != revision
    if args.require_clean and dirty:
        parser.error("checkout changed during evaluation; no benchmark report or lock was published")
    report = {
        "format": REPORT_FORMAT,
        "run_id": run_id,
        "created_utc": started.isoformat(),
        "dataset": args.dataset,
        "attack": "none",
        "config": str(args.config.resolve()),
        "dataset_config": str(args.dataset_config.resolve()),
        "data_root": str(args.data_root.resolve()),
        "thresholds": thresholds,
        "pixel_aggregation": "macro_per_image",
        **summary,
    }
    report_path = _save(report, args.output_dir)
    print(report_path)

    folder.mkdir(parents=True, exist_ok=True)
    fields = [
        "score", "status", "repetitive_suspected", "dominant_pairs", "strong_shifts",
        "matched_cells", "median_det_j", "keypoints", "inliers", "angle_deg", "scale",
        "median_sigma", "cfa_present", "cfa_strength",
        "iou", "f1", "mcc", "pixel_auc", "heat_in", "heat_out", "mask_fraction",
    ]
    with (folder / "samples.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["sample_id", "label", "has_mask"] + [f"{r.name}.{f}" for r in recorders for f in fields])
        for sample in tracked.samples:
            row = [sample.sample_id, sample.label, sample.mask_path is not None]
            for recorder in recorders:
                values = recorder.rows.get(sample.sample_id, {})
                row += [values.get(f) for f in fields]
            writer.writerow(row)

    selected_summary = {}
    if args.select_thresholds:
        locked_dir = args.output_dir / "locked_configs"
        locked_dir.mkdir(parents=True, exist_ok=True)
        for recorder in recorders:
            chosen = select_best_thresholds(recorder)
            selected_summary[recorder.name] = chosen
            cfg = {
                "runtime": {"data_root": "data/raw/test", "output_dir": "outputs/test"},
                "thresholds": {level: 0.5 if chosen[level] is None else chosen[level] for level in ("image", "pixel")},
                "provenance": {
                    "variant": recorder.name, "dataset": args.dataset, "manifest_sha256": manifest_hash,
                    "commit": revision, "uncommitted_changes": dirty, "validation_run_id": run_id,
                    "selected_thresholds": chosen,
                },
            }
            (locked_dir / f"locked_{recorder.name}.yaml").write_text(
                yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8",
            )

    (folder / "run.json").write_text(json.dumps({
        "run_id": run_id,
        "command": [sys.executable, "-m", __spec__.name if __spec__ else "experiment", *argv],
        "started_utc": started.isoformat(),
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "commit": revision, "uncommitted_changes": dirty, "manifest_sha256": manifest_hash,
        "variants": {k: list(v) for k, v in variants.items()},
        "manifest": str(args.manifest.resolve()) if args.manifest else None,
        "split": args.split,
        "config": report["config"],
        "thresholds": thresholds,
        "selected_thresholds": selected_summary or None,
        "every": args.every,
        "sample_ids": [s.sample_id for s in tracked.samples],
    }, indent=2), encoding="utf-8")
    print(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
