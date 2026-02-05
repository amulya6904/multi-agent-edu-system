import json
import logging
from typing import Any

from src.services.llm_client import LLMClient
from src.services.prompt_loader import load_prompt
from src.validators.response_validator import ensure_dict, extract_json_object
from src.validators.schema_validator import validate_payload


logger = logging.getLogger(__name__)


class GeneratorAgent:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm_client = llm_client or LLMClient()
        self._system_prompt = load_prompt("generator_prompt.txt")

    def generate(self, payload: dict[str, Any]) -> dict[str, Any]:
        errors = self._validate_input(payload)
        if errors:
            return {"ok": False, "data": None, "errors": errors, "raw": ""}

        user_message = json.dumps(payload, ensure_ascii=False)

        try:
            raw = self._llm_client.generate_text(
                system_prompt=self._system_prompt,
                user_message=user_message,
            )
        except Exception as exc:
            logger.exception("Generator LLM call failed")
            return {
                "ok": False,
                "data": None,
                "errors": [f"LLM call failed: {exc}"],
                "raw": "",
            }

        parsed, parse_err = extract_json_object(raw)
        if parse_err:
            return {"ok": False, "data": None, "errors": [parse_err], "raw": raw}

        parsed_dict, dict_err = ensure_dict(parsed)
        if dict_err:
            return {"ok": False, "data": None, "errors": [dict_err], "raw": raw}

        schema_errors = validate_payload(parsed_dict, "content.schema.json")
        if schema_errors:
            return {"ok": False, "data": None, "errors": schema_errors, "raw": raw}

        return {"ok": True, "data": parsed_dict, "errors": [], "raw": raw}

    @staticmethod
    def _validate_input(payload: dict[str, Any]) -> list[str]:
        if not isinstance(payload, dict):
            return [f"Input payload must be a dict, got {type(payload).__name__}."]

        errors: list[str] = []

        grade = payload.get("grade")
        topic = payload.get("topic")
        reviewer_feedback = payload.get("reviewer_feedback")

        if not isinstance(grade, int):
            errors.append("Input field 'grade' must be an integer.")
        if not isinstance(topic, str) or not topic.strip():
            errors.append("Input field 'topic' must be a non-empty string.")

        if "reviewer_feedback" in payload:
            if not isinstance(reviewer_feedback, list) or not all(
                isinstance(item, str) for item in reviewer_feedback
            ):
                errors.append(
                    "Optional input field 'reviewer_feedback' must be a list of strings."
                )

        return errors
