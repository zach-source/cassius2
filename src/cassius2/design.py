from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - depends on local environment
    yaml = None


DEFAULT_SPACING_SCALE = (4.0, 8.0, 12.0, 16.0, 24.0, 32.0, 40.0)
DEFAULT_TYPOGRAPHY_RAMP = (12.0, 14.0, 16.0, 18.0, 20.0, 24.0, 32.0, 40.0)
DEFAULT_READING_MEASURE_MAX_RATIO = 0.65
DEFAULT_MIN_HIT_WIDTH = 44.0
DEFAULT_MIN_HIT_HEIGHT = 44.0
DEFAULT_RADIUS_TOKENS = (0.0, 4.0, 8.0, 12.0, 16.0, 24.0, 999.0)
DEFAULT_SHADOW_TOKENS: tuple[str, ...] = ()


@dataclass(slots=True, frozen=True)
class DesignConfigOverride:
    spacing_scale: tuple[float, ...] | None = None
    typography_ramp: tuple[float, ...] | None = None
    reading_measure_max_ratio: float | None = None
    min_hit_width: float | None = None
    min_hit_height: float | None = None
    radius_tokens: tuple[float, ...] | None = None
    shadow_tokens: tuple[str, ...] | None = None


@dataclass(slots=True, frozen=True)
class DesignConfig:
    path: str | None = None
    spacing_scale: tuple[float, ...] = DEFAULT_SPACING_SCALE
    typography_ramp: tuple[float, ...] = DEFAULT_TYPOGRAPHY_RAMP
    reading_measure_max_ratio: float = DEFAULT_READING_MEASURE_MAX_RATIO
    min_hit_width: float = DEFAULT_MIN_HIT_WIDTH
    min_hit_height: float = DEFAULT_MIN_HIT_HEIGHT
    radius_tokens: tuple[float, ...] = DEFAULT_RADIUS_TOKENS
    shadow_tokens: tuple[str, ...] = DEFAULT_SHADOW_TOKENS
    component_overrides: dict[str, DesignConfigOverride] = field(default_factory=dict)

    def for_component(self, component_id: str | None) -> DesignConfig:
        if component_id is None:
            return self
        override = self.component_overrides.get(component_id)
        if override is None:
            return self
        return replace(
            self,
            spacing_scale=override.spacing_scale or self.spacing_scale,
            typography_ramp=override.typography_ramp or self.typography_ramp,
            reading_measure_max_ratio=override.reading_measure_max_ratio
            if override.reading_measure_max_ratio is not None
            else self.reading_measure_max_ratio,
            min_hit_width=override.min_hit_width if override.min_hit_width is not None else self.min_hit_width,
            min_hit_height=override.min_hit_height if override.min_hit_height is not None else self.min_hit_height,
            radius_tokens=override.radius_tokens or self.radius_tokens,
            shadow_tokens=override.shadow_tokens or self.shadow_tokens,
        )


def load_design_config(path: str | Path) -> DesignConfig:
    if yaml is None:
        raise RuntimeError("PyYAML is required to load design configs. Install with `pip install -e .`.")
    source_path = Path(path).resolve()
    payload = yaml.safe_load(source_path.read_text()) or {}
    config = parse_design_config(payload)
    return replace(config, path=str(source_path))


def parse_design_config(payload: dict[str, Any]) -> DesignConfig:
    if not isinstance(payload, dict):
        raise ValueError("design config must be a mapping")

    component_overrides: dict[str, DesignConfigOverride] = {}
    raw_overrides = payload.get("component_overrides", {})
    if raw_overrides is None:
        raw_overrides = {}
    if not isinstance(raw_overrides, dict):
        raise ValueError("design config `component_overrides` must be a mapping")
    for component_id, item in raw_overrides.items():
        if not isinstance(component_id, str) or not component_id.strip():
            raise ValueError("component override keys must be non-empty strings")
        if not isinstance(item, dict):
            raise ValueError(f"component override for `{component_id}` must be a mapping")
        component_overrides[component_id] = DesignConfigOverride(
            spacing_scale=_float_tuple(item.get("spacing_scale")),
            typography_ramp=_float_tuple(item.get("typography_ramp")),
            reading_measure_max_ratio=_optional_float(item.get("reading_measure_max_ratio")),
            min_hit_width=_optional_float(item.get("min_hit_width")),
            min_hit_height=_optional_float(item.get("min_hit_height")),
            radius_tokens=_float_tuple(item.get("radius_tokens")),
            shadow_tokens=_string_tuple(item.get("shadow_tokens")),
        )

    return DesignConfig(
        spacing_scale=_float_tuple(payload.get("spacing_scale")) or DEFAULT_SPACING_SCALE,
        typography_ramp=_float_tuple(payload.get("typography_ramp")) or DEFAULT_TYPOGRAPHY_RAMP,
        reading_measure_max_ratio=_optional_float(payload.get("reading_measure_max_ratio"))
        or DEFAULT_READING_MEASURE_MAX_RATIO,
        min_hit_width=_optional_float(payload.get("min_hit_width")) or DEFAULT_MIN_HIT_WIDTH,
        min_hit_height=_optional_float(payload.get("min_hit_height")) or DEFAULT_MIN_HIT_HEIGHT,
        radius_tokens=_float_tuple(payload.get("radius_tokens")) or DEFAULT_RADIUS_TOKENS,
        shadow_tokens=_string_tuple(payload.get("shadow_tokens")) or DEFAULT_SHADOW_TOKENS,
        component_overrides=component_overrides,
    )


def discover_design_config(*, cwd: Path | None = None, start_paths: list[Path] | None = None) -> DesignConfig | None:
    candidates: list[Path] = []
    if cwd is not None:
        candidates.append(cwd.resolve())
    for path in start_paths or []:
        resolved = path.resolve()
        candidates.append(resolved if resolved.is_dir() else resolved.parent)

    seen: set[Path] = set()
    for base in candidates:
        current = base
        while True:
            if current in seen:
                break
            seen.add(current)
            candidate = current / "cassius.design.yaml"
            if candidate.exists():
                return load_design_config(candidate)
            if current.parent == current:
                break
            current = current.parent
    return None


def design_config_to_dict(config: DesignConfig | None) -> dict[str, Any] | None:
    if config is None:
        return None
    return {
        "path": config.path,
        "spacing_scale": list(config.spacing_scale),
        "typography_ramp": list(config.typography_ramp),
        "reading_measure_max_ratio": config.reading_measure_max_ratio,
        "min_hit_width": config.min_hit_width,
        "min_hit_height": config.min_hit_height,
        "radius_tokens": list(config.radius_tokens),
        "shadow_tokens": list(config.shadow_tokens),
        "component_overrides": {
            key: {
                "spacing_scale": list(value.spacing_scale) if value.spacing_scale is not None else None,
                "typography_ramp": list(value.typography_ramp) if value.typography_ramp is not None else None,
                "reading_measure_max_ratio": value.reading_measure_max_ratio,
                "min_hit_width": value.min_hit_width,
                "min_hit_height": value.min_hit_height,
                "radius_tokens": list(value.radius_tokens) if value.radius_tokens is not None else None,
                "shadow_tokens": list(value.shadow_tokens) if value.shadow_tokens is not None else None,
            }
            for key, value in sorted(config.component_overrides.items())
        },
    }


def _float_tuple(value: Any) -> tuple[float, ...] | None:
    if value is None:
        return None
    if not isinstance(value, list) or not value:
        raise ValueError("design config numeric token sets must be non-empty lists")
    return tuple(float(item) for item in value)


def _string_tuple(value: Any) -> tuple[str, ...] | None:
    if value is None:
        return None
    if not isinstance(value, list) or not value:
        raise ValueError("design config string token sets must be non-empty lists")
    items: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("design config string token sets must contain non-empty strings")
        items.append(item.strip())
    return tuple(items)


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)
