"""Resolve training options for one AI-deep variant."""

import argparse
from math import isfinite
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
_CONFIG_DIR = REPO_ROOT / "configs/ai_deep"
_OPTIONS = {
    "epochs": (int, "maximum number of training epochs"),
    "patience": (int, "consecutive validation epochs without improvement before stopping (default: 0, disabled)"),
    "image_size": (int, "square input size, divisible by 4"),
    "batch_size": (int, "images per training batch"),
    "learning_rate": (float, "Adam learning rate"),
    "seed": (int, "sample ordering and model initialization seed"),
    "workers": (int, "number of PyTorch data loader workers"),
    "cpu_threads": (int, "number of PyTorch CPU threads"),
}


def _flag(name: str) -> str:
    return "--" + name.replace("_", "-")


def add_training_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", type=Path,
                        help="training YAML overrides (defaults: configs/ai_deep/<variant>.yaml)")
    for name, (kind, description) in _OPTIONS.items():
        parser.add_argument(_flag(name), type=kind, help=f"{description}; overrides the training YAML")


def _read_config(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping of AI-deep training options")
    for key in data:
        if not isinstance(key, str) or key not in _OPTIONS:
            raise ValueError(f"{path}: unknown AI-deep training option {key!r}")
    return data


def resolve_training_arguments(parser: argparse.ArgumentParser, args: argparse.Namespace, *, variant: str) -> None:
    """Apply CLI > custom YAML > variant YAML and validate effective values."""
    try:
        default_config = _CONFIG_DIR / f"{variant}.yaml"
        args.config = args.config.resolve() if args.config is not None else default_config
        settings = _read_config(default_config)
        if args.config != default_config:
            settings.update(_read_config(args.config))
        settings.setdefault("patience", 0)
        for name, (kind, _) in _OPTIONS.items():
            value = getattr(args, name)
            if value is None:
                if name not in settings:
                    raise ValueError(f"missing AI-deep training option {name!r}")
                value = settings[name]
            accepted = (int, float) if kind is float else (int,)
            if type(value) not in accepted:
                raise ValueError(f"{name} must be {'numeric' if kind is float else 'an integer'}")
            setattr(args, name, kind(value))
    except (OSError, ValueError, OverflowError, yaml.YAMLError) as exc:
        parser.error(str(exc))

    if args.image_size < 16 or args.image_size % 4:
        parser.error("image_size must be divisible by 4 and at least 16")
    if min(args.epochs, args.batch_size, args.cpu_threads) < 1 or args.workers < 0:
        parser.error("epochs, batch_size and cpu_threads must be positive; workers cannot be negative")
    if args.patience < 0:
        parser.error("patience cannot be negative")
    if not isfinite(args.learning_rate) or args.learning_rate <= 0:
        parser.error("learning_rate must be finite and positive")


def training_cli(args: argparse.Namespace) -> list[str]:
    """Forward the resolved options to a child training run."""
    options = ["--config", str(args.config)]
    for name in _OPTIONS:
        options.extend((_flag(name), str(getattr(args, name))))
    return options
