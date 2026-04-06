from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator


@dataclass(slots=True, frozen=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

    @classmethod
    def from_sequence(cls, values: list[float] | tuple[float, ...]) -> "Rect":
        if len(values) != 4:
            raise ValueError(f"expected 4 values for Rect, got {len(values)}")
        return cls(float(values[0]), float(values[1]), float(values[2]), float(values[3]))

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def area(self) -> float:
        return max(self.width, 0.0) * max(self.height, 0.0)

    @property
    def is_empty(self) -> bool:
        return self.width <= 0 or self.height <= 0

    def intersects(self, other: "Rect") -> bool:
        return not (
            self.right <= other.x
            or other.right <= self.x
            or self.bottom <= other.y
            or other.bottom <= self.y
        )

    def intersection(self, other: "Rect") -> "Rect | None":
        left = max(self.x, other.x)
        top = max(self.y, other.y)
        right = min(self.right, other.right)
        bottom = min(self.bottom, other.bottom)
        if right <= left or bottom <= top:
            return None
        return Rect(left, top, right - left, bottom - top)

    def contains(self, other: "Rect") -> bool:
        return (
            self.x <= other.x
            and self.y <= other.y
            and self.right >= other.right
            and self.bottom >= other.bottom
        )

    def is_inside(self, *, width: float, height: float) -> bool:
        return self.x >= 0 and self.y >= 0 and self.right <= width and self.bottom <= height


@dataclass(slots=True, frozen=True)
class TextBox:
    bounds: Rect
    start: int
    length: int


@dataclass(slots=True)
class LayoutBox:
    bounds: Rect
    offset_rect: Rect | None = None
    client_rect: Rect | None = None
    scroll_rect: Rect | None = None
    layout_text: str | None = None
    paint_order: int | None = None
    is_stacking_context: bool = False
    text_boxes: list[TextBox] = field(default_factory=list)


@dataclass(slots=True, frozen=True)
class NodeRef:
    document_index: int
    node_index: int
    backend_node_id: int | None
    frame_id: str | None


@dataclass(slots=True, frozen=True)
class AccessibilityNode:
    ax_node_id: str | None = None
    backend_node_id: int | None = None
    role: str | None = None
    name: str | None = None
    ignored: bool | None = None
    raw: dict | None = None


@dataclass(slots=True)
class LayoutNode:
    ref: NodeRef
    node_type: int
    node_name: str
    node_value: str
    attributes: dict[str, str] = field(default_factory=dict)
    text_value: str | None = None
    input_value: str | None = None
    input_checked: bool | None = None
    option_selected: bool | None = None
    pseudo_type: str | None = None
    pseudo_identifier: str | None = None
    shadow_root_type: str | None = None
    origin_url: str | None = None
    current_source_url: str | None = None
    is_clickable: bool = False
    styles: dict[str, str] = field(default_factory=dict)
    layout: LayoutBox | None = None
    ax: AccessibilityNode | None = None
    children: list["LayoutNode"] = field(default_factory=list)

    @property
    def id(self) -> str:
        return f"d{self.ref.document_index}:n{self.ref.node_index}"

    @property
    def bounds(self) -> Rect | None:
        return self.layout.bounds if self.layout is not None else None

    def walk(self) -> Iterator["LayoutNode"]:
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass(slots=True, frozen=True)
class PageMetadata:
    url: str
    title: str
    viewport_width: int
    viewport_height: int
    device_scale_factor: float
    content_width: float | None = None
    content_height: float | None = None
    scroll_x: float | None = None
    scroll_y: float | None = None
    frame_id: str | None = None


@dataclass(slots=True, frozen=True)
class InstrumentationPayload:
    version: int | None = None
    state: Any = None
    state_available: bool = False
    hints: dict[str, str] = field(default_factory=dict)
    hints_available: bool = False
    errors: tuple[str, ...] = ()


@dataclass(slots=True)
class PageSnapshot:
    metadata: PageMetadata
    document_roots: list[LayoutNode]
    all_nodes: list[LayoutNode]
    nodes_by_backend_id: dict[int, LayoutNode]
    instrumentation: InstrumentationPayload | None = None

    @property
    def root(self) -> LayoutNode | None:
        return self.document_roots[0] if self.document_roots else None

    @property
    def viewport_rect(self) -> Rect:
        return Rect(
            float(self.metadata.scroll_x or 0.0),
            float(self.metadata.scroll_y or 0.0),
            float(self.metadata.viewport_width),
            float(self.metadata.viewport_height),
        )

    def walk(self) -> Iterator[LayoutNode]:
        for root in self.document_roots:
            yield from root.walk()
