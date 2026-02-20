"""Parse index-based actions from LLM output and resolve to coordinates.

Supports both formats:
1. Index-based: {"name": "Tap", "arguments": {"element": 3}}
2. Coordinate-based: {"name": "Tap", "arguments": {"x": 540, "y": 1200}}
3. Python-style: tap(3) or tap(540, 1200)

When an element index is provided, resolves to the center coordinates
of that element from the current UIElement list.
"""

import re

from app.utils.xml_utils import UIElement


def resolve_action(action: dict, elements: list[UIElement]) -> dict:
    """Resolve element index references to actual (x, y) coordinates.

    If action has 'element' key in arguments, look up the UIElement by index
    and replace with center coordinates.
    """
    args = action.get("arguments", {})

    # Check for element index reference
    elem_idx = args.get("element") or args.get("index") or args.get("elem")
    if elem_idx is not None:
        try:
            idx = int(elem_idx)
            for e in elements:
                if e.index == idx:
                    args["x"] = e.center[0]
                    args["y"] = e.center[1]
                    args.pop("element", None)
                    args.pop("index", None)
                    args.pop("elem", None)
                    action["resolved_element"] = {
                        "index": idx,
                        "label": e.label,
                        "bounds": e.bounds,
                    }
                    break
        except (ValueError, TypeError):
            pass

    action["arguments"] = args
    return action


def parse_python_action(text: str) -> dict | None:
    """Parse Python-style function calls from LLM output.

    Examples:
        tap(3) → {"name": "Tap", "arguments": {"element": 3}}
        tap(540, 1200) → {"name": "Tap", "arguments": {"x": 540, "y": 1200}}
        swipe(540, 800, 540, 400) → {"name": "Swipe", "arguments": {...}}
        type("hello") → {"name": "Type", "arguments": {"text": "hello"}}
    """
    # Match function call pattern
    match = re.search(r'(\w+)\s*\((.*?)\)', text, re.DOTALL)
    if not match:
        return None

    func_name = match.group(1).lower()
    args_str = match.group(2).strip()

    if func_name == "tap":
        args = _parse_args(args_str)
        if len(args) == 1:
            return {"name": "Tap", "arguments": {"element": int(args[0])}}
        elif len(args) >= 2:
            return {"name": "Tap", "arguments": {"x": int(args[0]), "y": int(args[1])}}

    elif func_name == "swipe":
        args = _parse_args(args_str)
        if len(args) >= 4:
            return {"name": "Swipe", "arguments": {
                "x1": int(args[0]), "y1": int(args[1]),
                "x2": int(args[2]), "y2": int(args[3]),
            }}

    elif func_name in ("type", "text", "input_text"):
        # Extract string argument
        str_match = re.search(r'["\'](.+?)["\']', args_str)
        if str_match:
            return {"name": "Type", "arguments": {"text": str_match.group(1)}}

    elif func_name == "back":
        return {"name": "Back", "arguments": {}}

    elif func_name == "home":
        return {"name": "Home", "arguments": {}}

    elif func_name == "enter":
        return {"name": "Enter", "arguments": {}}

    elif func_name == "wait":
        return {"name": "Wait", "arguments": {}}

    elif func_name in ("finish", "done", "stop"):
        return {"name": "Finish", "arguments": {}}

    return None


def _parse_args(args_str: str) -> list[str]:
    """Parse comma-separated arguments, stripping quotes."""
    if not args_str:
        return []
    return [a.strip().strip("'\"") for a in args_str.split(",")]
