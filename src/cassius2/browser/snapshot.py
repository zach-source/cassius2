from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .emulation import ViewportConfig

DEFAULT_COMPUTED_STYLES: tuple[str, ...] = (
    "display",
    "position",
    "z-index",
    "width",
    "height",
    "min-width",
    "min-height",
    "max-width",
    "max-height",
    "box-sizing",
    "margin-top",
    "margin-right",
    "margin-bottom",
    "margin-left",
    "padding-top",
    "padding-right",
    "padding-bottom",
    "padding-left",
    "overflow-x",
    "overflow-y",
    "flex-direction",
    "flex-wrap",
    "justify-content",
    "align-items",
    "align-self",
    "flex-grow",
    "flex-shrink",
    "flex-basis",
    "grid-template-columns",
    "grid-template-rows",
    "grid-auto-flow",
    "grid-column-start",
    "grid-column-end",
    "grid-row-start",
    "grid-row-end",
    "top",
    "right",
    "bottom",
    "left",
    "visibility",
    "opacity",
    "transform",
    "white-space",
    "overflow-wrap",
    "word-break",
    "text-overflow",
    "-webkit-line-clamp",
    "font-size",
    "line-height",
    "font-weight",
    "font-family",
    "letter-spacing",
    "text-align",
    "color",
    "background-color",
    "box-shadow",
    "border-top-left-radius",
    "border-top-right-radius",
    "border-bottom-right-radius",
    "border-bottom-left-radius",
    "pointer-events",
    "aspect-ratio",
    "object-fit",
    "object-position",
)


@dataclass(slots=True)
class CaptureArtifacts:
    """Raw capture payloads returned from CDP plus a little page metadata."""

    url: str
    title: str
    html: str
    viewport: ViewportConfig
    raw_snapshot: dict[str, Any]
    raw_ax_tree: dict[str, Any] | None
    raw_instrumentation: dict[str, Any] | None = None
    screenshot_png: bytes | None = None
    scroll_x: float | None = None
    scroll_y: float | None = None


_INSTRUMENTATION_CAPTURE_JS = r"""
() => {
  const payload = {
    version: null,
    state: null,
    state_available: false,
    hints: null,
    hints_available: false,
    errors: [],
  };

  const pushError = (label, error) => {
    const message =
      error && typeof error === "object" && "message" in error
        ? String(error.message)
        : String(error);
    payload.errors.push(`${label}: ${message}`);
  };

  const cloneJson = (value, label) => {
    try {
      return JSON.parse(JSON.stringify(value));
    } catch (error) {
      pushError(label, error);
      return null;
    }
  };

  try {
    const bridge = globalThis.window && globalThis.window.__cassius;
    if (!bridge || typeof bridge !== "object") {
      return payload;
    }
    if (typeof bridge.version === "number") {
      payload.version = Math.trunc(bridge.version);
    }
    if (typeof bridge.getState === "function") {
      try {
        payload.state = cloneJson(bridge.getState(), "getState");
        payload.state_available = true;
      } catch (error) {
        pushError("getState", error);
      }
    }
    if (typeof bridge.getHints === "function") {
      try {
        const rawHints = cloneJson(bridge.getHints(), "getHints");
        if (rawHints && typeof rawHints === "object" && !Array.isArray(rawHints)) {
          payload.hints = Object.fromEntries(
            Object.entries(rawHints).filter(
              ([key, value]) => typeof key === "string" && typeof value === "string" && value.trim().length > 0
            )
          );
        } else if (rawHints !== null) {
          payload.errors.push("getHints: expected a plain object");
        }
        payload.hints_available = true;
      } catch (error) {
        pushError("getHints", error);
      }
    }
  } catch (error) {
    pushError("bridge", error);
  }
  return payload;
}
"""


async def _enable_domains(cdp: Any, *, include_ax_tree: bool) -> None:
    await cdp.send("DOM.enable")
    await cdp.send("CSS.enable")
    await cdp.send("DOMSnapshot.enable")
    if include_ax_tree:
        await cdp.send("Accessibility.enable")


async def _disable_domains(cdp: Any, *, include_ax_tree: bool) -> None:
    if include_ax_tree:
        await cdp.send("Accessibility.disable")
    await cdp.send("DOMSnapshot.disable")
    await cdp.send("CSS.disable")
    await cdp.send("DOM.disable")


async def capture_page(
    page: Any,
    cdp: Any,
    *,
    viewport: ViewportConfig,
    computed_styles: Iterable[str] = DEFAULT_COMPUTED_STYLES,
    include_ax_tree: bool = True,
    include_screenshot: bool = False,
    full_page_screenshot: bool = True,
    pre_capture_delay_ms: int | None = None,
) -> CaptureArtifacts:
    """Capture a Chromium-computed page snapshot using raw CDP.

    This function intentionally returns raw protocol payloads. Interpretation and
    schema-decoding belong in the IR normalization layer.
    """

    if pre_capture_delay_ms and pre_capture_delay_ms > 0:
        await page.wait_for_timeout(pre_capture_delay_ms)

    await _enable_domains(cdp, include_ax_tree=include_ax_tree)
    try:
        requested_styles = list(computed_styles)
        raw_snapshot = await cdp.send(
            "DOMSnapshot.captureSnapshot",
            {
                "computedStyles": requested_styles,
                "includePaintOrder": True,
                "includeDOMRects": True,
            },
        )
        raw_snapshot["requestedComputedStyles"] = requested_styles
        raw_ax_tree = (
            await cdp.send("Accessibility.getFullAXTree") if include_ax_tree else None
        )
        raw_instrumentation = await page.evaluate(_INSTRUMENTATION_CAPTURE_JS)
        scroll_state = await page.evaluate(
            "() => ({scrollX: window.scrollX || 0, scrollY: window.scrollY || 0})"
        )
        screenshot_png = (
            await page.screenshot(full_page=full_page_screenshot)
            if include_screenshot
            else None
        )
        html = await page.content()
        title = await page.title()
        return CaptureArtifacts(
            url=page.url,
            title=title,
            html=html,
            viewport=viewport,
            raw_snapshot=raw_snapshot,
            raw_ax_tree=raw_ax_tree,
            raw_instrumentation=raw_instrumentation if isinstance(raw_instrumentation, dict) else None,
            screenshot_png=screenshot_png,
            scroll_x=float(scroll_state.get("scrollX", 0.0)),
            scroll_y=float(scroll_state.get("scrollY", 0.0)),
        )
    finally:
        await _disable_domains(cdp, include_ax_tree=include_ax_tree)
