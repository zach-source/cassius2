from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class RawFixtureSpec:
    name: str
    page: str
    width: int = 1280
    height: int = 900
    delay_ms: int = 100


RAW_FIXTURE_SPECS: tuple[RawFixtureSpec, ...] = (
    RawFixtureSpec(name="static-single-document", page="static-single-document.html"),
    RawFixtureSpec(name="wrapped-text", page="wrapped-text.html", width=420, height=500),
    RawFixtureSpec(name="overflow", page="overflow.html", width=360, height=320),
    RawFixtureSpec(name="iframe-parent", page="iframe-parent.html", width=700, height=500),
    RawFixtureSpec(name="stacking-context", page="stacking-context.html", width=500, height=400),
    RawFixtureSpec(name="shadow-dom", page="shadow-dom.html", delay_ms=150),
    RawFixtureSpec(name="hidden-states", page="hidden-states.html", width=600, height=320),
    RawFixtureSpec(name="form-controls", page="form-controls.html", width=600, height=360),
    RawFixtureSpec(name="nested-overflow", page="nested-overflow.html", width=480, height=360),
    RawFixtureSpec(name="query-semantics", page="query-semantics.html", width=700, height=420),
    RawFixtureSpec(name="tab-order", page="tab-order.html", width=720, height=480),
    RawFixtureSpec(name="pseudo-elements", page="pseudo-elements.html", width=640, height=360),
    RawFixtureSpec(name="transform-heavy", page="transform-heavy.html", width=640, height=420),
)


def raw_fixture_names() -> list[str]:
    return [spec.name for spec in RAW_FIXTURE_SPECS]


def raw_fixture_spec(name: str) -> RawFixtureSpec:
    for spec in RAW_FIXTURE_SPECS:
        if spec.name == name:
            return spec
    raise KeyError(f"unknown raw fixture `{name}`")
