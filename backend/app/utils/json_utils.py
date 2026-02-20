"""Extract JSON from LLM responses. Adapted from MobileAgent-E's extract_json_object."""

import json
import re


def extract_json(text: str, json_type: str = "dict") -> dict | list | None:
    # Remove comments
    text = re.sub(r"//.*", "", text)
    text = re.sub(r"#\s.*", "", text)

    # Try parsing entire text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try extracting from ```json code blocks
    match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Fallback: regex extraction
    pattern = r"({.*?})" if json_type == "dict" else r"(\[.*?\])"
    for m in re.findall(pattern, text, re.DOTALL):
        try:
            return json.loads(m)
        except json.JSONDecodeError:
            continue

    return None
