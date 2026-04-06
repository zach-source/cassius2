from __future__ import annotations

from collections import defaultdict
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
from ..browser.snapshot import CaptureArtifacts


def _string_at(strings: list[str], index: int | None) -> str | None:
    if index is None:
        return None
    if index < 0 or index >= len(strings):
        return None
    return strings[index]


def _rare_map(raw: dict[str, Any] | None) -> dict[int, Any]:
    if not raw:
        return {}
    indexes = raw.get("index", [])
    values = raw.get("value")
    if values is None:
        return {int(idx): True for idx in indexes}
    return {int(idx): values[pos] for pos, idx in enumerate(indexes)}


def _decode_attrs(flat_indices: list[int] | None, strings: list[str]) -> dict[str, str]:
    if not flat_indices:
        return {}
    flattened = [_string_at(strings, idx) or "" for idx in flat_indices]
    attrs: dict[str, str] = {}
    for i in range(0, len(flattened), 2):
        if i + 1 < len(flattened):
            attrs[flattened[i]] = flattened[i + 1]
    return attrs


def _rect_at(rects: list[list[float]] | None, index: int) -> Rect | None:
    if not rects:
        return None
    if index < 0 or index >= len(rects):
        return None
    raw_rect = rects[index]
    if raw_rect is None or len(raw_rect) != 4:
        return None
    return Rect.from_sequence(raw_rect)


def _ax_name(raw_ax_node: dict[str, Any]) -> str | None:
    raw_name = raw_ax_node.get("name")
    if isinstance(raw_name, dict):
        return raw_name.get("value")
    if isinstance(raw_name, str):
        return raw_name
    return None


def _ax_role(raw_ax_node: dict[str, Any]) -> str | None:
    raw_role = raw_ax_node.get("role")
    if isinstance(raw_role, dict):
        return raw_role.get("value")
    if isinstance(raw_role, str):
        return raw_role
    return None


def _build_ax_index(raw_ax_tree: dict[str, Any] | None) -> dict[int, AccessibilityNode]:
    if not raw_ax_tree:
        return {}
    nodes = raw_ax_tree.get("nodes", [])
    indexed: dict[int, AccessibilityNode] = {}
    for raw in nodes:
        backend_id = raw.get("backendDOMNodeId")
        if backend_id is None:
            continue
        indexed[int(backend_id)] = AccessibilityNode(
            ax_node_id=raw.get("nodeId"),
            backend_node_id=int(backend_id),
            role=_ax_role(raw),
            name=_ax_name(raw),
            ignored=raw.get("ignored"),
            raw=raw,
        )
    return indexed


def normalize_capture(artifacts: CaptureArtifacts) -> PageSnapshot:
    """Normalize a `DOMSnapshot.captureSnapshot` payload into rich Python objects.

    The parser is intentionally forgiving. Missing optional fields become `None`
    or empty collections. Multi-document captures are preserved as multiple
    `document_roots`; iframe stitching can be layered on later.
    """

    raw_snapshot = artifacts.raw_snapshot
    strings: list[str] = raw_snapshot.get("strings", [])
    documents: list[dict[str, Any]] = raw_snapshot.get("documents", [])
    ax_index = _build_ax_index(artifacts.raw_ax_tree)

    document_roots: list[LayoutNode] = []
    all_nodes: list[LayoutNode] = []
    nodes_by_backend_id: dict[int, LayoutNode] = {}
    metadata: PageMetadata | None = None

    for document_index, document in enumerate(documents):
        nodes = document.get("nodes", {})
        layout = document.get("layout", {})
        text_boxes = document.get("textBoxes", {})

        parent_index = nodes.get("parentIndex", [])
        node_type = nodes.get("nodeType", [])
        node_name = nodes.get("nodeName", [])
        node_value = nodes.get("nodeValue", [])
        backend_node_id = nodes.get("backendNodeId", [])
        attributes = nodes.get("attributes", [])

        text_value_map = _rare_map(nodes.get("textValue"))
        input_value_map = _rare_map(nodes.get("inputValue"))
        input_checked_map = _rare_map(nodes.get("inputChecked"))
        option_selected_map = _rare_map(nodes.get("optionSelected"))
        pseudo_type_map = _rare_map(nodes.get("pseudoType"))
        pseudo_identifier_map = _rare_map(nodes.get("pseudoIdentifier"))
        shadow_root_type_map = _rare_map(nodes.get("shadowRootType"))
        is_clickable_map = _rare_map(nodes.get("isClickable"))
        origin_url_map = _rare_map(nodes.get("originURL"))
        current_source_url_map = _rare_map(nodes.get("currentSourceURL"))

        layout_node_index = layout.get("nodeIndex", [])
        layout_bounds = layout.get("bounds", [])
        layout_styles = layout.get("styles", [])
        layout_text = layout.get("text", [])
        layout_paint_orders = layout.get("paintOrders", [])
        layout_stacking_map = _rare_map(layout.get("stackingContexts"))
        layout_offset_rects = layout.get("offsetRects")
        layout_client_rects = layout.get("clientRects")
        layout_scroll_rects = layout.get("scrollRects")

        text_box_layout_index = text_boxes.get("layoutIndex", [])
        text_box_bounds = text_boxes.get("bounds", [])
        text_box_start = text_boxes.get("start", [])
        text_box_length = text_boxes.get("length", [])

        style_by_node: dict[int, dict[str, str]] = {}
        layout_by_node: dict[int, LayoutBox] = {}
        text_boxes_by_layout: dict[int, list[TextBox]] = defaultdict(list)

        for i, owning_layout_index in enumerate(text_box_layout_index):
            try:
                bounds = Rect.from_sequence(text_box_bounds[i])
            except (IndexError, ValueError):
                continue
            start = int(text_box_start[i]) if i < len(text_box_start) else 0
            length = int(text_box_length[i]) if i < len(text_box_length) else 0
            text_boxes_by_layout[int(owning_layout_index)].append(
                TextBox(bounds=bounds, start=start, length=length)
            )

        requested_names = list(artifacts.raw_snapshot.get("requestedComputedStyles", []))
        if not requested_names:
            from ..browser.snapshot import DEFAULT_COMPUTED_STYLES

            requested_names = list(DEFAULT_COMPUTED_STYLES)

        for layout_index, dom_node_index in enumerate(layout_node_index):
            style_values = layout_styles[layout_index] if layout_index < len(layout_styles) else []
            style_map: dict[str, str] = {}
            for prop_index, value_index in enumerate(style_values):
                if prop_index >= len(requested_names):
                    break
                value = _string_at(strings, int(value_index))
                if value is not None:
                    style_map[requested_names[prop_index]] = value
            style_by_node[int(dom_node_index)] = style_map

            bounds = _rect_at(layout_bounds, layout_index)
            if bounds is None:
                continue
            layout_by_node[int(dom_node_index)] = LayoutBox(
                bounds=bounds,
                offset_rect=_rect_at(layout_offset_rects, layout_index),
                client_rect=_rect_at(layout_client_rects, layout_index),
                scroll_rect=_rect_at(layout_scroll_rects, layout_index),
                layout_text=_string_at(strings, layout_text[layout_index])
                if layout_index < len(layout_text)
                else None,
                paint_order=int(layout_paint_orders[layout_index])
                if layout_index < len(layout_paint_orders)
                else None,
                is_stacking_context=bool(layout_stacking_map.get(layout_index, False)),
                text_boxes=text_boxes_by_layout.get(layout_index, []),
            )

        per_document_nodes: list[LayoutNode] = []
        for idx in range(len(node_type)):
            raw_backend_id = backend_node_id[idx] if idx < len(backend_node_id) else None
            backend_id_int = int(raw_backend_id) if raw_backend_id is not None else None
            frame_id = _string_at(strings, document.get("frameId"))
            node = LayoutNode(
                ref=NodeRef(
                    document_index=document_index,
                    node_index=idx,
                    backend_node_id=backend_id_int,
                    frame_id=frame_id,
                ),
                node_type=int(node_type[idx]),
                node_name=_string_at(strings, node_name[idx]) or "",
                node_value=_string_at(strings, node_value[idx]) or "",
                attributes=_decode_attrs(attributes[idx] if idx < len(attributes) else None, strings),
                text_value=_string_at(strings, text_value_map.get(idx)),
                input_value=_string_at(strings, input_value_map.get(idx)),
                input_checked=bool(input_checked_map[idx]) if idx in input_checked_map else None,
                option_selected=bool(option_selected_map[idx]) if idx in option_selected_map else None,
                pseudo_type=_string_at(strings, pseudo_type_map.get(idx)),
                pseudo_identifier=_string_at(strings, pseudo_identifier_map.get(idx)),
                shadow_root_type=_string_at(strings, shadow_root_type_map.get(idx)),
                origin_url=_string_at(strings, origin_url_map.get(idx)),
                current_source_url=_string_at(strings, current_source_url_map.get(idx)),
                is_clickable=bool(is_clickable_map.get(idx, False)),
                styles=style_by_node.get(idx, {}),
                layout=layout_by_node.get(idx),
                ax=ax_index.get(backend_id_int) if backend_id_int is not None else None,
            )
            per_document_nodes.append(node)
            all_nodes.append(node)
            if backend_id_int is not None:
                nodes_by_backend_id[backend_id_int] = node

        roots_for_document: list[LayoutNode] = []
        for idx, node in enumerate(per_document_nodes):
            parent = parent_index[idx] if idx < len(parent_index) else -1
            if parent is None or int(parent) < 0:
                roots_for_document.append(node)
            else:
                per_document_nodes[int(parent)].children.append(node)

        document_roots.extend(roots_for_document)

        if metadata is None:
            metadata = PageMetadata(
                url=artifacts.url,
                title=artifacts.title,
                viewport_width=artifacts.viewport.width,
                viewport_height=artifacts.viewport.height,
                device_scale_factor=artifacts.viewport.device_scale_factor,
                content_width=float(document.get("contentWidth"))
                if document.get("contentWidth") is not None
                else None,
                content_height=float(document.get("contentHeight"))
                if document.get("contentHeight") is not None
                else None,
                scroll_x=(
                    float(document.get("scrollOffsetX"))
                    if document.get("scrollOffsetX") is not None
                    else artifacts.scroll_x
                ),
                scroll_y=(
                    float(document.get("scrollOffsetY"))
                    if document.get("scrollOffsetY") is not None
                    else artifacts.scroll_y
                ),
                frame_id=_string_at(strings, document.get("frameId")),
            )

    if metadata is None:
        metadata = PageMetadata(
            url=artifacts.url,
            title=artifacts.title,
            viewport_width=artifacts.viewport.width,
            viewport_height=artifacts.viewport.height,
            device_scale_factor=artifacts.viewport.device_scale_factor,
        )

    return PageSnapshot(
        metadata=metadata,
        document_roots=document_roots,
        all_nodes=all_nodes,
        nodes_by_backend_id=nodes_by_backend_id,
        instrumentation=_normalize_instrumentation(artifacts.raw_instrumentation),
    )


def _normalize_instrumentation(raw: dict[str, Any] | None) -> InstrumentationPayload | None:
    if not isinstance(raw, dict):
        return None
    raw_hints = raw.get("hints")
    hints: dict[str, str] = {}
    if isinstance(raw_hints, dict):
        for key, value in raw_hints.items():
            if isinstance(key, str) and isinstance(value, str) and value.strip():
                hints[key] = value.strip()
    raw_errors = raw.get("errors")
    errors: list[str] = []
    if isinstance(raw_errors, list):
        for item in raw_errors:
            if isinstance(item, str) and item.strip():
                errors.append(item.strip())
    version = raw.get("version")
    version_value = int(version) if isinstance(version, (int, float)) and not isinstance(version, bool) else None
    return InstrumentationPayload(
        version=version_value,
        state=raw.get("state"),
        state_available=bool(raw.get("state_available", False)),
        hints=hints,
        hints_available=bool(raw.get("hints_available", False)),
        errors=tuple(errors),
    )
