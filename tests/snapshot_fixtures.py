from __future__ import annotations

from cassius2.ir.model import AccessibilityNode, LayoutBox, LayoutNode, NodeRef, PageMetadata, PageSnapshot, Rect


def sample_snapshot() -> PageSnapshot:
    root = _node(
        0,
        "html",
        bounds=Rect(0, 0, 200, 120),
        styles={
            "display": "block",
            "overflow-x": "visible",
            "overflow-y": "visible",
            "visibility": "visible",
            "opacity": "1",
        },
    )
    hero = _node(
        1,
        "div",
        bounds=Rect(0, 0, 200, 120),
        attrs={"id": "hero", "class": "hero shell"},
        styles={
            "display": "block",
            "overflow-x": "hidden",
            "overflow-y": "hidden",
            "visibility": "visible",
            "opacity": "1",
        },
    )
    cta = _node(
        2,
        "button",
        bounds=Rect(170, 20, 80, 30),
        attrs={"id": "cta", "class": "primary cta"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        ax=AccessibilityNode(role="button", name="Get Started"),
        layout_text="Get Started",
    )
    secondary = _node(
        3,
        "button",
        bounds=Rect(10, 20, 90, 30),
        attrs={"id": "secondary", "class": "secondary"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        ax=AccessibilityNode(role="button", name="Learn More"),
        layout_text="Learn More",
    )
    badge = _node(
        4,
        "div",
        bounds=Rect(180, 25, 20, 20),
        attrs={"class": "badge"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout_text="!",
    )

    root.children.append(hero)
    hero.children.extend([cta, secondary, badge])

    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test",
            title="Example",
            viewport_width=200,
            viewport_height=120,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, hero, cta, secondary, badge],
        nodes_by_backend_id={
            100: root,
            101: hero,
            102: cta,
            103: secondary,
            104: badge,
        },
    )


def _node(
    index: int,
    node_name: str,
    *,
    bounds: Rect,
    attrs: dict[str, str] | None = None,
    styles: dict[str, str] | None = None,
    ax: AccessibilityNode | None = None,
    layout_text: str | None = None,
) -> LayoutNode:
    return LayoutNode(
        ref=NodeRef(document_index=0, node_index=index, backend_node_id=100 + index, frame_id="main"),
        node_type=1,
        node_name=node_name,
        node_value="",
        attributes=attrs or {},
        styles=styles or {},
        layout=LayoutBox(bounds=bounds, layout_text=layout_text),
        ax=ax,
    )
