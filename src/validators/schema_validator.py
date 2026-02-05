import json
from pathlib import Path
from typing import Any

from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError


_SCHEMAS_DIR = Path(__file__).resolve().parents[1] / "schemas"


def _load_schema(schema_name: str) -> tuple[dict[str, Any] | None, str | None]:
    schema_path = _SCHEMAS_DIR / schema_name
    if not schema_path.is_file():
        return None, f"Schema file not found: {schema_path}"

    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        return None, (
            f"Invalid JSON in schema file '{schema_name}' at line {exc.lineno}, "
            f"column {exc.colno}: {exc.msg}"
        )

    if not isinstance(schema, dict):
        return None, f"Schema file '{schema_name}' must contain a JSON object."

    return schema, None


def validate_payload(payload: dict, schema_name: str) -> list[str]:
    schema, load_error = _load_schema(schema_name)
    if load_error:
        return [load_error]

    try:
        validator = Draft7Validator(schema)
    except SchemaError as exc:
        return [f"Invalid JSON Schema in file '{schema_name}': {exc.message}"]

    errors = sorted(
        validator.iter_errors(payload),
        key=lambda err: ([str(p) for p in err.path], err.message),
    )

    messages: list[str] = []
    for error in errors:
        location = ".".join(str(part) for part in error.path)
        if location:
            messages.append(f"{location}: {error.message}")
        else:
            messages.append(error.message)

    return messages
