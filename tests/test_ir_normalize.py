from __future__ import annotations

from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.snapshot import CaptureArtifacts
from cassius2.ir.normalize import normalize_capture


def test_normalize_capture_ignores_empty_optional_rects() -> None:
    artifacts = CaptureArtifacts(
        url="https://example.test",
        title="Example",
        html="<html><body><button id='cta'>Get Started</button></body></html>",
        viewport=ViewportConfig(width=320, height=200),
        raw_snapshot={
            "strings": [
                "HTML",
                "BODY",
                "BUTTON",
                "",
                "id",
                "cta",
                "display",
                "block",
                "Get Started",
                "main-frame",
            ],
            "documents": [
                {
                    "frameId": 9,
                    "nodes": {
                        "parentIndex": [-1, 0, 1],
                        "nodeType": [1, 1, 1],
                        "nodeName": [0, 1, 2],
                        "nodeValue": [3, 3, 3],
                        "backendNodeId": [100, 101, 102],
                        "attributes": [[], [], [4, 5]],
                    },
                    "layout": {
                        "nodeIndex": [0, 1, 2],
                        "bounds": [
                            [0, 0, 320, 200],
                            [0, 0, 320, 200],
                            [10, 20, 100, 48],
                        ],
                        "styles": [[7], [7], [7]],
                        "text": [-1, -1, 8],
                        "paintOrders": [0, 1, 2],
                        "offsetRects": [[], [], []],
                        "clientRects": [[], [], []],
                        "scrollRects": [[], [], []],
                    },
                    "textBoxes": {
                        "layoutIndex": [2],
                        "bounds": [[10, 20, 100, 48]],
                        "start": [0],
                        "length": [11],
                    },
                }
            ],
            "requestedComputedStyles": ["display"],
        },
        raw_ax_tree=None,
    )

    snapshot = normalize_capture(artifacts)

    assert snapshot.root is not None
    button = snapshot.nodes_by_backend_id[102]
    assert button.layout is not None
    assert button.layout.offset_rect is None
    assert button.layout.client_rect is None
    assert button.layout.scroll_rect is None
    assert button.layout.layout_text == "Get Started"


def test_normalize_capture_uses_explicit_scroll_fallbacks() -> None:
    artifacts = CaptureArtifacts(
        url="https://example.test",
        title="Example",
        html="<html><body></body></html>",
        viewport=ViewportConfig(width=320, height=200),
        raw_snapshot={
            "strings": ["HTML", "", "main-frame"],
            "documents": [
                {
                    "frameId": 2,
                    "nodes": {
                        "parentIndex": [-1],
                        "nodeType": [1],
                        "nodeName": [0],
                        "nodeValue": [1],
                        "backendNodeId": [100],
                        "attributes": [[]],
                    },
                    "layout": {
                        "nodeIndex": [0],
                        "bounds": [[0, 0, 320, 600]],
                        "styles": [[]],
                        "text": [-1],
                        "paintOrders": [0],
                    },
                    "textBoxes": {},
                }
            ],
        },
        raw_ax_tree=None,
        scroll_x=12,
        scroll_y=180,
    )

    snapshot = normalize_capture(artifacts)

    assert snapshot.metadata.scroll_x == 12
    assert snapshot.metadata.scroll_y == 180


def test_normalize_capture_preserves_optional_instrumentation() -> None:
    artifacts = CaptureArtifacts(
        url="https://example.test",
        title="Instrumented",
        html="<html><body><div id='app'></div></body></html>",
        viewport=ViewportConfig(width=320, height=200),
        raw_snapshot={
            "strings": ["HTML", "", "main-frame"],
            "documents": [
                {
                    "frameId": 2,
                    "nodes": {
                        "parentIndex": [-1],
                        "nodeType": [1],
                        "nodeName": [0],
                        "nodeValue": [1],
                        "backendNodeId": [100],
                        "attributes": [[]],
                    },
                    "layout": {
                        "nodeIndex": [0],
                        "bounds": [[0, 0, 320, 200]],
                        "styles": [[]],
                        "text": [-1],
                        "paintOrders": [0],
                    },
                    "textBoxes": {},
                }
            ],
        },
        raw_ax_tree=None,
        raw_instrumentation={
            "version": 1,
            "state": {"selected": {"id": "card-2"}},
            "state_available": True,
            "hints": {"workingSurface": "#app"},
            "hints_available": True,
            "errors": ["getHints: noop"],
        },
    )

    snapshot = normalize_capture(artifacts)

    assert snapshot.instrumentation is not None
    assert snapshot.instrumentation.state_available is True
    assert snapshot.instrumentation.state == {"selected": {"id": "card-2"}}
    assert snapshot.instrumentation.hints["workingSurface"] == "#app"
    assert snapshot.instrumentation.errors == ("getHints: noop",)
