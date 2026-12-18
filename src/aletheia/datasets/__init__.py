"""Dispatch local dataset IDs using a YAML staging configuration."""

from pathlib import Path
from typing import Any

import yaml
from yaml.nodes import MappingNode

from aletheia.core.base import BaseDataset

from .autosplice import AutoSpliceDataset
from .casia2 import Casia2Dataset
from .cocoglide import CocoGlideDataset
from .columbia import ColumbiaDataset
from .comofod import CoMoFoDDataset

_LOADERS = {cls.name: cls for cls in (Casia2Dataset, ColumbiaDataset, CoMoFoDDataset, AutoSpliceDataset, CocoGlideDataset)}


class _ConfigLoader(yaml.SafeLoader):
    """Only string mapping keys are meaningful here; never silently drop duplicates."""

    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[str, Any]:
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ValueError(f"Dataset configuration keys must be strings (line {key_node.start_mark.line + 1})")
            if key in result:
                raise ValueError(f"Duplicate dataset configuration key: {key!r}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def create_dataset(name: str, config_path: Path, data_root: Path | None = None) -> BaseDataset:
    """Open a named staging directory. Relative overrides resolve against the working directory."""
    if name not in _LOADERS:
        raise ValueError(f"Unknown dataset {name!r}; choose from: {', '.join(_LOADERS)}")
    config_path = Path(config_path)
    with config_path.open(encoding="utf-8") as stream:
        try:
            config = yaml.load(stream, Loader=_ConfigLoader)
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f"Invalid dataset configuration {config_path}: {exc}") from exc
    if not isinstance(config, dict) or not isinstance(config.get("datasets"), dict):
        raise ValueError(f"Expected a 'datasets' mapping in {config_path}")
    entry = config["datasets"].get(name)
    if not isinstance(entry, dict) or set(entry) != {"directory"}:
        raise ValueError(f"Expected datasets.{name}.directory in {config_path} (no other entry keys)")
    directory = entry["directory"]
    if not isinstance(directory, str) or not directory.strip():
        raise ValueError(f"Expected nonempty datasets.{name}.directory in {config_path}")
    subdir = Path(directory)
    if not subdir.parts or subdir.anchor or ".." in subdir.parts:
        raise ValueError(f"Expected a relative dataset subdirectory, got {directory!r}")
    if data_root is None:
        root = config.get("data_root")
        if not isinstance(root, str) or not root.strip():
            raise ValueError(f"Expected a 'data_root' path in {config_path}")
        data_root = config_path.parent / root
    return _LOADERS[name]((Path(data_root) / subdir).resolve())
