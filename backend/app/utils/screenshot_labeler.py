"""Draw numbered labels on screenshots for UI elements.

Adapted from OpenPhone's draw_bbox_multi() in utils_mobile/utils.py.
Uses Pillow (no OpenCV dependency needed) to draw numbered bounding boxes
on screenshots so the VLM can reference elements by index.
"""

import os

from PIL import Image, ImageDraw, ImageFont

from app.utils.xml_utils import UIElement

# Colors for element labels (cycling through for visual distinction)
LABEL_COLORS = [
    (255, 0, 0),     # Red
    (0, 150, 0),     # Green
    (0, 0, 255),     # Blue
    (255, 165, 0),   # Orange
    (128, 0, 128),   # Purple
    (0, 128, 128),   # Teal
    (255, 0, 255),   # Magenta
    (0, 100, 0),     # Dark Green
]


def label_screenshot(
    screenshot_path: str,
    elements: list[UIElement],
    output_path: str | None = None,
) -> str:
    """Draw numbered bounding boxes on a screenshot.

    Args:
        screenshot_path: Path to the original screenshot image.
        elements: List of UIElements with index and bounds.
        output_path: Where to save labeled image. Defaults to *_labeled.jpg.

    Returns:
        Path to the labeled screenshot.
    """
    if not output_path:
        base, ext = os.path.splitext(screenshot_path)
        output_path = f"{base}_labeled{ext}"

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    img = Image.open(screenshot_path).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Try to use a larger font; fall back to default
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        small_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
            small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        except (OSError, IOError):
            font = ImageFont.load_default()
            small_font = font

    for elem in elements:
        color = LABEL_COLORS[elem.index % len(LABEL_COLORS)]
        x1, y1, x2, y2 = elem.bounds

        # Draw bounding box
        draw.rectangle([x1, y1, x2, y2], outline=color, width=2)

        # Draw index label with background
        label = str(elem.index)
        bbox = draw.textbbox((0, 0), label, font=font)
        label_w = bbox[2] - bbox[0] + 8
        label_h = bbox[3] - bbox[1] + 4

        # Position label at top-left corner of element
        lx, ly = x1, max(y1 - label_h - 2, 0)
        draw.rectangle([lx, ly, lx + label_w, ly + label_h], fill=color)
        draw.text((lx + 4, ly + 1), label, fill=(255, 255, 255), font=font)

    img.save(output_path, "JPEG", quality=85)
    return output_path
