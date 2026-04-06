from __future__ import annotations

from pathlib import Path
from typing import Any

from .model import (
    AccessibilityNode,
    InstrumentationPayload,
    LayoutBox,
    LayoutNode,
    NodeRef,
    PageMetadata,
    PageSnapshot,
    Rect,
    TextBox,
)

SNAPSHOT_SCHEMA = "cassius2.page_snapshot"
SNAPSHOT_VERSION = 1


def snapshot_to_dict(snapshot: PageSnapshot) -> dict[str, Any]:
    payload = {
        "schema": SNAPSHOT_SCHEMA,
        "version": SNAPSHOT_VERSION,
        "metadata": _metadata_to_dict(snapshot.metadata),
        "document_roots": [_node_to_dict(node) for node in snapshot.document_roots],
    }
    if snapshot.instrumentation is not None:
        payload["instrumentation"] = _instrumentation_to_dict(snapshot.instrumentation)
    return payload


def snapshot_from_dict(payload: dict[str, Any]) -> PageSnapshot:
    if not isinstance(payload, dict):
        raise ValueError("snapshot payload must be a mapping")
    schema = payload.get("schema")
    version = payload.get("version")
    if schema != SNAPSHOT_SCHEMA:
        raise ValueError(f"unsupported snapshot schema `{schema}`")
    if version != SNAPSHOT_VERSION:
        raise ValueError(f"unsupported snapshot version `{version}`")

    metadata = _metadata_from_dict(payload.get("metadata"))
    raw_roots = payload.get("document_roots")
    if not isinstance(raw_roots, list):
        raise ValueError("snapshot payload must define `document_roots`")
    document_roots = [_node_from_dict(item) for item in raw_roots]

    all_nodes: list[LayoutNode] = []
    nodes_by_backend_id: dict[int, LayoutNode] = {}
    for root in document_roots:
        for node in root.walk():
            all_nodes.append(node)
            if node.ref.backend_node_id is not None:
                nodes_by_backend_id[node.ref.backend_node_id] = node
    return PageSnapshot(
        metadata=metadata,
        document_roots=document_roots,
        all_nodes=all_nodes,
        nodes_by_backend_id=nodes_by_backend_id,
        instrumentation=_instrumentation_from_dict(payload.get("instrumentation")),
    )


def write_snapshot(snapshot: PageSnapshot, path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(_json_dumps(snapshot_to_dict(snapshot)))
    return destination


def load_snapshot(path: str | Path) -> PageSnapshot:
    import json

    payload = json.loads(Path(path).read_text())
    return snapshot_from_dict(payload)


def inspect_snapshot(snapshot: PageSnapshot) -> dict[str, Any]:
    document_count = len(snapshot.document_roots)
    ax_nodes = sum(1 for node in snapshot.all_nodes if node.ax is not None)
    laid_out_nodes = sum(1 for node in snapshot.all_nodes if node.layout is not None)
    clickable_nodes = sum(1 for node in snapshot.all_nodes if node.is_clickable)
    summary = {
        "schema": SNAPSHOT_SCHEMA,
        "version": SNAPSHOT_VERSION,
        "url": snapshot.metadata.url,
        "title": snapshot.metadata.title,
        "document_count": document_count,
        "node_count": len(snapshot.all_nodes),
        "laid_out_node_count": laid_out_nodes,
        "ax_node_count": ax_nodes,
        "clickable_node_count": clickable_nodes,
        "viewport": {
            "width": snapshot.metadata.viewport_width,
            "height": snapshot.metadata.viewport_height,
            "device_scale_factor": snapshot.metadata.device_scale_factor,
        },
    }
    if snapshot.instrumentation is not None:
        summary["instrumentation"] = {
            "version": snapshot.instrumentation.version,
            "state_available": snapshot.instrumentation.state_available,
            "hints_available": snapshot.instrumentation.hints_available,
            "hint_keys": sorted(snapshot.instrumentation.hints.keys()),
            "error_count": len(snapshot.instrumentation.errors),
        }
    return summary


def _metadata_to_dict(metadata: PageMetadata) -> dict[str, Any]:
    return {
        "url": metadata.url,
        "title": metadata.title,
        "viewport_width": metadata.viewport_width,
        "viewport_height": metadata.viewport_height,
        "device_scale_factor": metadata.device_scale_factor,
        "content_width": metadata.content_width,
        "content_height": metadata.content_height,
        "scroll_x": metadata.scroll_x,
        "scroll_y": metadata.scroll_y,
        "frame_id": metadata.frame_id,
    }


def _metadata_from_dict(payload: Any) -> PageMetadata:
    if not isinstance(payload, dict):
        raise ValueError("snapshot metadata must be a mapping")
    return PageMetadata(
        url=str(payload["url"]),
        title=str(payload["title"]),
        viewport_width=int(payload["viewport_width"]),
        viewport_height=int(payload["viewport_height"]),
        device_scale_factor=float(payload["device_scale_factor"]),
        content_width=_optional_float(payload.get("content_width")),
        content_height=_optional_float(payload.get("content_height")),
        scroll_x=_optional_float(payload.get("scroll_x")),
        scroll_y=_optional_float(payload.get("scroll_y")),
        frame_id=_optional_str(payload.get("frame_id")),
    )


def _instrumentation_to_dict(payload: InstrumentationPayload) -> dict[str, Any]:
    return {
        "version": payload.version,
        "state": payload.state,
        "state_available": payload.state_available,
        "hints": dict(sorted(payload.hints.items())),
        "hints_available": payload.hints_available,
        "errors": list(payload.errors),
    }


def _instrumentation_from_dict(payload: Any) -> InstrumentationPayload | None:
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise ValueError("snapshot instrumentation must be a mapping")
    hints = payload.get("hints")
    if hints is None:
        hints_payload: dict[str, str] = {}
    elif isinstance(hints, dict):
        hints_payload = {
            str(key): str(value)
            for key, value in hints.items()
            if isinstance(key, str) and isinstance(value, str) and value.strip()
        }
    else:
        raise ValueError("snapshot instrumentation `hints` must be a mapping when present")
    errors = payload.get("errors")
    if errors is None:
        error_items: tuple[str, ...] = ()
    elif isinstance(errors, list):
        error_items = tuple(str(item) for item in errors if isinstance(item, str) and item.strip())
    else:
        raise ValueError("snapshot instrumentation `errors` must be a list when present")
    version = payload.get("version")
    if version is not None and not isinstance(version, int):
        raise ValueError("snapshot instrumentation `version` must be an integer when present")
    return InstrumentationPayload(
        version=version,
        state=payload.get("state"),
        state_available=bool(payload.get("state_available", False)),
        hints=hints_payload,
        hints_available=bool(payload.get("hints_available", False)),
        errors=error_items,
    )


def _node_to_dict(node: LayoutNode) -> dict[str, Any]:
    return {
        "ref": {
            "document_index": node.ref.document_index,
            "node_index": node.ref.node_index,
            "backend_node_id": node.ref.backend_node_id,
            "frame_id": node.ref.frame_id,
        },
        "node_type": node.node_type,
        "node_name": node.node_name,
        "node_value": node.node_value,
        "attributes": dict(node.attributes),
        "text_value": node.text_value,
        "input_value": node.input_value,
        "input_checked": node.input_checked,
        "option_selected": node.option_selected,
        "pseudo_type": node.pseudo_type,
        "pseudo_identifier": node.pseudo_identifier,
        "shadow_root_type": node.shadow_root_type,
        "origin_url": node.origin_url,
        "current_source_url": node.current_source_url,
        "is_clickable": node.is_clickable,
        "styles": dict(sorted(node.styles.items())),
        "layout": _layout_to_dict(node.layout),
        "ax": _ax_to_dict(node.ax),
        "children": [_node_to_dict(child) for child in node.children],
    }


def _node_from_dict(payload: Any) -> LayoutNode:
    if not isinstance(payload, dict):
        raise ValueError("snapshot node must be a mapping")
    raw_ref = payload.get("ref")
    if not isinstance(raw_ref, dict):
        raise ValueError("snapshot node must define `ref`")
    return LayoutNode(
        ref=NodeRef(
            document_index=int(raw_ref["document_index"]),
            node_index=int(raw_ref["node_index"]),
            backend_node_id=_optional_int(raw_ref.get("backend_node_id")),
            frame_id=_optional_str(raw_ref.get("frame_id")),
        ),
        node_type=int(payload["node_type"]),
        node_name=str(payload["node_name"]),
        node_value=str(payload["node_value"]),
        attributes=_string_map(payload.get("attributes")),
        text_value=_optional_str(payload.get("text_value")),
        input_value=_optional_str(payload.get("input_value")),
        input_checked=_optional_bool(payload.get("input_checked")),
        option_selected=_optional_bool(payload.get("option_selected")),
        pseudo_type=_optional_str(payload.get("pseudo_type")),
        pseudo_identifier=_optional_str(payload.get("pseudo_identifier")),
        shadow_root_type=_optional_str(payload.get("shadow_root_type")),
        origin_url=_optional_str(payload.get("origin_url")),
        current_source_url=_optional_str(payload.get("current_source_url")),
        is_clickable=bool(payload.get("is_clickable", False)),
        styles=_string_map(payload.get("styles")),
        layout=_layout_from_dict(payload.get("layout")),
        ax=_ax_from_dict(payload.get("ax")),
        children=[_node_from_dict(child) for child in _list_value(payload.get("children"))],
    )


def _layout_to_dict(layout: LayoutBox | None) -> dict[str, Any] | None:
    if layout is None:
        return None
    return {
        "bounds": _rect_to_dict(layout.bounds),
        "offset_rect": _rect_to_dict(layout.offset_rect),
        "client_rect": _rect_to_dict(layout.client_rect),
        "scroll_rect": _rect_to_dict(layout.scroll_rect),
        "layout_text": layout.layout_text,
        "paint_order": layout.paint_order,
        "is_stacking_context": layout.is_stacking_context,
        "text_boxes": [_text_box_to_dict(item) for item in layout.text_boxes],
    }


def _layout_from_dict(payload: Any) -> LayoutBox | None:
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise ValueError("snapshot layout must be a mapping")
    bounds = _rect_from_dict(payload.get("bounds"))
    if bounds is None:
        raise ValueError("snapshot layout must define `bounds`")
    return LayoutBox(
        bounds=bounds,
        offset_rect=_rect_from_dict(payload.get("offset_rect")),
        client_rect=_rect_from_dict(payload.get("client_rect")),
        scroll_rect=_rect_from_dict(payload.get("scroll_rect")),
        layout_text=_optional_str(payload.get("layout_text")),
        paint_order=_optional_int(payload.get("paint_order")),
        is_stacking_context=bool(payload.get("is_stacking_context", False)),
        text_boxes=[_text_box_from_dict(item) for item in _list_value(payload.get("text_boxes"))],
    )


def _text_box_to_dict(text_box: TextBox) -> dict[str, Any]:
    return {
        "bounds": _rect_to_dict(text_box.bounds),
        "start": text_box.start,
        "length": text_box.length,
    }


def _text_box_from_dict(payload: Any) -> TextBox:
    if not isinstance(payload, dict):
        raise ValueError("snapshot text box must be a mapping")
    bounds = _rect_from_dict(payload.get("bounds"))
    if bounds is None:
        raise ValueError("snapshot text box must define `bounds`")
    return TextBox(bounds=bounds, start=int(payload["start"]), length=int(payload["length"]))


def _rect_to_dict(rect: Rect | None) -> dict[str, float] | None:
    if rect is None:
        return None
    return {
        "x": rect.x,
        "y": rect.y,
        "width": rect.width,
        "height": rect.height,
    }


def _rect_from_dict(payload: Any) -> Rect | None:
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise ValueError("snapshot rect must be a mapping")
    return Rect(
        x=float(payload["x"]),
        y=float(payload["y"]),
        width=float(payload["width"]),
        height=float(payload["height"]),
    )


def _ax_to_dict(ax: AccessibilityNode | None) -> dict[str, Any] | None:
    if ax is None:
        return None
    return {
        "ax_node_id": ax.ax_node_id,
        "backend_node_id": ax.backend_node_id,
        "role": ax.role,
        "name": ax.name,
        "ignored": ax.ignored,
    }


def _ax_from_dict(payload: Any) -> AccessibilityNode | None:
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise ValueError("snapshot ax node must be a mapping")
    return AccessibilityNode(
        ax_node_id=_optional_str(payload.get("ax_node_id")),
        backend_node_id=_optional_int(payload.get("backend_node_id")),
        role=_optional_str(payload.get("role")),
        name=_optional_str(payload.get("name")),
        ignored=_optional_bool(payload.get("ignored")),
        raw=None,
    )


def _string_map(payload: Any) -> dict[str, str]:
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise ValueError("expected a mapping of string values")
    return {str(key): str(value) for key, value in payload.items()}


def _list_value(payload: Any) -> list[Any]:
    if payload is None:
        return []
    if not isinstance(payload, list):
        raise ValueError("expected a list value")
    return payload


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _optional_bool(value: Any) -> bool | None:
    if value is None:
        return None
    return bool(value)


def _json_dumps(payload: dict[str, Any]) -> str:
    import json

    return json.dumps(payload, indent=2, sort_keys=True) + "\n"
