from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator


@dataclass(slots=True, frozen=True)
class ViewportConfig:
    """Defines a browser context's viewport and related emulation knobs.

    The defaults are intentionally conservative so the same object can be used
    for quick local experiments and CI runs.
    """

    width: int
    height: int = 900
    device_scale_factor: float = 1.0
    is_mobile: bool = False
    has_touch: bool = False
    color_scheme: str | None = None
    reduced_motion: str | None = None
    locale: str | None = None
    timezone_id: str | None = None
    user_agent: str | None = None
    extra_http_headers: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.width <= 0:
            raise ValueError("width must be > 0")
        if self.height <= 0:
            raise ValueError("height must be > 0")
        if self.device_scale_factor <= 0:
            raise ValueError("device_scale_factor must be > 0")

    @property
    def viewport(self) -> dict[str, int]:
        return {"width": self.width, "height": self.height}

    def context_options(self) -> dict[str, Any]:
        """Return Playwright `browser.new_context(...)` options."""

        options: dict[str, Any] = {
            "viewport": self.viewport,
            "device_scale_factor": self.device_scale_factor,
            "is_mobile": self.is_mobile,
            "has_touch": self.has_touch,
        }
        if self.color_scheme is not None:
            options["color_scheme"] = self.color_scheme
        if self.reduced_motion is not None:
            options["reduced_motion"] = self.reduced_motion
        if self.locale is not None:
            options["locale"] = self.locale
        if self.timezone_id is not None:
            options["timezone_id"] = self.timezone_id
        if self.user_agent is not None:
            options["user_agent"] = self.user_agent
        if self.extra_http_headers:
            options["extra_http_headers"] = dict(self.extra_http_headers)
        return options

    def as_metadata(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "device_scale_factor": self.device_scale_factor,
            "is_mobile": self.is_mobile,
            "has_touch": self.has_touch,
            "color_scheme": self.color_scheme,
            "reduced_motion": self.reduced_motion,
            "locale": self.locale,
            "timezone_id": self.timezone_id,
            "user_agent": self.user_agent,
        }


@dataclass(slots=True, frozen=True)
class SweepSpec:
    """Defines an inclusive width sweep.

    Example:
        SweepSpec(start=320, stop=1440, step=16)
    """

    start: int
    stop: int
    step: int = 16
    height: int = 900
    base: ViewportConfig | None = None

    def __post_init__(self) -> None:
        if self.start <= 0 or self.stop <= 0:
            raise ValueError("start and stop must be > 0")
        if self.stop < self.start:
            raise ValueError("stop must be >= start")
        if self.step <= 0:
            raise ValueError("step must be > 0")
        if self.height <= 0:
            raise ValueError("height must be > 0")

    def widths(self) -> range:
        return range(self.start, self.stop + 1, self.step)

    def iter_viewports(self) -> Iterator[ViewportConfig]:
        base = self.base or ViewportConfig(width=self.start, height=self.height)
        for width in self.widths():
            yield ViewportConfig(
                width=width,
                height=self.height,
                device_scale_factor=base.device_scale_factor,
                is_mobile=base.is_mobile,
                has_touch=base.has_touch,
                color_scheme=base.color_scheme,
                reduced_motion=base.reduced_motion,
                locale=base.locale,
                timezone_id=base.timezone_id,
                user_agent=base.user_agent,
                extra_http_headers=dict(base.extra_http_headers),
            )


def sweep_widths(start: int, stop: int, step: int = 16) -> list[int]:
    """Convenience helper for callers that only need widths."""

    return list(SweepSpec(start=start, stop=stop, step=step).widths())
