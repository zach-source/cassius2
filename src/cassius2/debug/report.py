"""JSON and artifact helpers for layout check reports."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
import json
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - depends on local environment
    yaml = None


def write_json_report(payload: Any, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(_to_jsonable(payload), indent=2, sort_keys=True) + "\n")
    return destination


def write_png(data: bytes, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return destination


def write_text_report(text: str, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text)
    return destination


def write_yaml_report(payload: Any, path: str | Path) -> Path:
    if yaml is None:
        raise RuntimeError("PyYAML is required to write YAML reports. Install with `pip install -e .`.")
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(yaml.safe_dump(_to_jsonable(payload), sort_keys=False))
    return destination


def _to_jsonable(payload: Any) -> Any:
    if is_dataclass(payload):
        return _to_jsonable(asdict(payload))
    if isinstance(payload, dict):
        return {str(key): _to_jsonable(value) for key, value in payload.items()}
    if isinstance(payload, (list, tuple)):
        return [_to_jsonable(item) for item in payload]
    if isinstance(payload, Path):
        return str(payload)
    return payload
