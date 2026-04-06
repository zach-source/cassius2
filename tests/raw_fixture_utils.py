from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.snapshot import CaptureArtifacts

from browser_fixture_utils import FIXTURE_ROOT

RAW_ROOT = FIXTURE_ROOT / "raw"
RAW_CAPTURE_SCHEMA = "cassius2.capture_fixture"
RAW_CAPTURE_VERSION = 1


def raw_fixture_path(name: str) -> Path:
    return (RAW_ROOT / f"{name}.capture.json").resolve()


def write_raw_fixture(
    *,
    name: str,
    source_page: str,
    artifacts: CaptureArtifacts,
) -> Path:
    payload = {
        "schema": RAW_CAPTURE_SCHEMA,
        "version": RAW_CAPTURE_VERSION,
        "name": name,
        "source_page": source_page,
        "url": f"fixture://{source_page}",
        "title": artifacts.title,
        "viewport": artifacts.viewport.as_metadata(),
        "html": artifacts.html,
        "raw_snapshot": _stabilize_raw_snapshot(artifacts.raw_snapshot),
        "raw_ax_tree": _stabilize_raw_ax_tree(artifacts.raw_ax_tree),
        "raw_instrumentation": artifacts.raw_instrumentation,
    }
    destination = raw_fixture_path(name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return destination


def load_raw_fixture(name: str) -> CaptureArtifacts:
    payload = json.loads(raw_fixture_path(name).read_text())
    if payload.get("schema") != RAW_CAPTURE_SCHEMA:
        raise ValueError(f"unsupported raw fixture schema `{payload.get('schema')}`")
    if payload.get("version") != RAW_CAPTURE_VERSION:
        raise ValueError(f"unsupported raw fixture version `{payload.get('version')}`")

    viewport_payload = payload["viewport"]
    viewport = ViewportConfig(
        width=int(viewport_payload["width"]),
        height=int(viewport_payload["height"]),
        device_scale_factor=float(viewport_payload.get("device_scale_factor", 1.0)),
        is_mobile=bool(viewport_payload.get("is_mobile", False)),
        has_touch=bool(viewport_payload.get("has_touch", False)),
        color_scheme=viewport_payload.get("color_scheme"),
        reduced_motion=viewport_payload.get("reduced_motion"),
        locale=viewport_payload.get("locale"),
        timezone_id=viewport_payload.get("timezone_id"),
        user_agent=viewport_payload.get("user_agent"),
    )
    return CaptureArtifacts(
        url=str(payload["url"]),
        title=str(payload["title"]),
        html=str(payload["html"]),
        viewport=viewport,
        raw_snapshot=payload["raw_snapshot"],
        raw_ax_tree=payload.get("raw_ax_tree"),
        raw_instrumentation=payload.get("raw_instrumentation"),
    )


def _stabilize_raw_snapshot(raw_snapshot: dict[str, Any]) -> dict[str, Any]:
    payload = deepcopy(raw_snapshot)
    strings = payload.get("strings", [])
    documents = payload.get("documents", [])
    for index, document in enumerate(documents):
        frame_id = document.get("frameId")
        if isinstance(frame_id, int) and 0 <= frame_id < len(strings):
            strings[frame_id] = f"frame-{index}"
    return payload


def _stabilize_raw_ax_tree(raw_ax_tree: dict[str, Any] | None) -> dict[str, Any] | None:
    if raw_ax_tree is None:
        return None
    payload = deepcopy(raw_ax_tree)
    nodes = payload.get("nodes", [])
    node_id_map: dict[Any, str] = {}
    for index, node in enumerate(nodes):
        original = node.get("nodeId")
        if original is not None:
            node_id_map[original] = f"ax-{index}"
    for index, node in enumerate(nodes):
        if node.get("nodeId") in node_id_map:
            node["nodeId"] = node_id_map[node["nodeId"]]
        if isinstance(node.get("childIds"), list):
            node["childIds"] = [node_id_map.get(child_id, child_id) for child_id in node["childIds"]]
    return payload
