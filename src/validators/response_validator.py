import json
import logging
import re
from typing import Any


logger = logging.getLogger(__name__)


_CODE_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.IGNORECASE | re.DOTALL)


def ensure_dict(value: Any) -> tuple[dict | None, str | None]:
    if isinstance(value, dict):
        return value, None
    return None, f"Expected a JSON object, got {type(value).__name__}."


def _try_load_json(text: str) -> tuple[Any | None, str | None]:
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"JSON parse error: {exc.msg} (line {exc.lineno}, column {exc.colno})"


def extract_json_object(text: str) -> tuple[dict | None, str | None]:
    if not isinstance(text, str):
        return None, f"Expected text as str, got {type(text).__name__}."

    raw = text.strip()
    if not raw:
        return None, "Response text is empty."

    parsed, err = _try_load_json(raw)
    if err is None:
        return ensure_dict(parsed)

    fenced_match = _CODE_FENCE_RE.match(raw)
    if fenced_match:
        fenced_content = fenced_match.group(1).strip()
        parsed, err = _try_load_json(fenced_content)
        if err is None:
            return ensure_dict(parsed)

    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None, "Could not locate a JSON object in the response text."

    candidate = raw[start : end + 1].strip()
    parsed, err = _try_load_json(candidate)
    if err is None:
        return ensure_dict(parsed)

    logger.debug("Failed to parse extracted JSON candidate.")
    return None, f"Failed to parse JSON object from response. {err}"
