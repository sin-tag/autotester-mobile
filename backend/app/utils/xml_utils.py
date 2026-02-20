"""Android UI hierarchy XML parser and compressor.

Adapted from OpenPhone's UIXMLTree (utils_mobile/xml_tool.py).
Parses uiautomator dump XML → extracts interactive elements with bounding boxes
→ produces compact text representation for LLM context.
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass


@dataclass
class UIElement:
    """A single interactive UI element extracted from the XML hierarchy."""
    index: int  # 1-based index for LLM reference
    text: str
    content_desc: str
    resource_id: str
    class_name: str
    bounds: tuple[int, int, int, int]  # x1, y1, x2, y2
    center: tuple[int, int]
    clickable: bool
    scrollable: bool

    @property
    def label(self) -> str:
        """Human-readable label for this element."""
        if self.text:
            return self.text
        if self.content_desc:
            return self.content_desc
        if self.resource_id:
            return self.resource_id.split("/")[-1]
        return self.class_name.split(".")[-1]


def parse_bounds(bounds_str: str) -> tuple[int, int, int, int]:
    """Parse '[x1,y1][x2,y2]' into (x1, y1, x2, y2)."""
    parts = bounds_str.replace("][", ",").strip("[]").split(",")
    return int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])


def extract_elements(xml_path: str, screen_w: int = 1080, screen_h: int = 2340) -> list[UIElement]:
    """Extract interactive UI elements from uiautomator XML dump.

    Adapted from OpenPhone's traverse_tree() in simple_vision_executor.py.
    Filters for clickable/focusable/scrollable elements with non-zero area.
    """
    try:
        tree = ET.parse(xml_path)
    except ET.ParseError:
        return []

    elements: list[UIElement] = []
    seen_centers: set[tuple[int, int]] = set()
    idx = 1

    for elem in tree.iter():
        attrib = elem.attrib
        if "bounds" not in attrib:
            continue

        # Check if element is interactive
        clickable = attrib.get("clickable", "false") == "true"
        focusable = attrib.get("focusable", "false") == "true"
        scrollable = attrib.get("scrollable", "false") == "true"

        # Also include elements with text/content-desc even if not marked clickable
        text = attrib.get("text", "").strip()
        content_desc = attrib.get("content-desc", "").strip()
        has_content = bool(text or content_desc)

        if not (clickable or focusable or scrollable or has_content):
            continue

        try:
            x1, y1, x2, y2 = parse_bounds(attrib["bounds"])
        except (ValueError, IndexError):
            continue

        # Filter out zero-area and off-screen elements
        if x2 <= x1 or y2 <= y1:
            continue
        if x1 >= screen_w or y1 >= screen_h or x2 <= 0 or y2 <= 0:
            continue

        # Filter system bar elements (status bar + navigation bar)
        if y2 <= 80 or y1 >= screen_h - 120:
            continue

        center = ((x1 + x2) // 2, (y1 + y2) // 2)

        # Deduplicate elements at same center (within 5px tolerance)
        too_close = False
        for sc in seen_centers:
            if abs(center[0] - sc[0]) <= 5 and abs(center[1] - sc[1]) <= 5:
                too_close = True
                break
        if too_close:
            continue

        seen_centers.add(center)

        elements.append(UIElement(
            index=idx,
            text=text,
            content_desc=content_desc,
            resource_id=attrib.get("resource-id", ""),
            class_name=attrib.get("class", ""),
            bounds=(x1, y1, x2, y2),
            center=center,
            clickable=clickable,
            scrollable=scrollable,
        ))
        idx += 1

    return elements


def elements_to_text(elements: list[UIElement]) -> str:
    """Convert UI elements to compact text for LLM context.

    Format: [1] "Login" Button (540, 1200) | [2] "Email" EditText (540, 800) | ...
    """
    lines = []
    for e in elements:
        class_short = e.class_name.split(".")[-1] if e.class_name else "View"
        label = e.label
        if len(label) > 40:
            label = label[:37] + "..."
        lines.append(f'[{e.index}] "{label}" {class_short} ({e.center[0]}, {e.center[1]})')
    return "\n".join(lines)
