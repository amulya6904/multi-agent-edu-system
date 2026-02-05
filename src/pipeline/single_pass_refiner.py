from typing import Any

from src.pipeline.state import PipelineState


def run_single_pass_refinement(state: PipelineState, generator_agent: Any, reviewer_agent: Any) -> PipelineState:
    if state.refined:
        state.errors.append("Refinement already performed; skipping additional refinement pass.")
        return state

    if not isinstance(state.review1, dict):
        state.errors.append("Missing or invalid first review result; cannot run refinement.")
        return state

    status = state.review1.get("status")
    if status == "pass":
        return state

    if status != "fail":
        state.errors.append("First review status is missing or invalid; expected 'pass' or 'fail'.")
        return state

    grade = state.input_payload.get("grade")
    topic = state.input_payload.get("topic")
    if not isinstance(grade, int) or not isinstance(topic, str) or not topic.strip():
        state.errors.append("Input payload is missing valid 'grade' and/or 'topic' for refinement.")
        return state

    state.refined = True
    feedback = state.review1.get("feedback", [])
    if not isinstance(feedback, list):
        feedback = []
        state.errors.append("Reviewer feedback is not a list; proceeding with empty feedback.")

    generate_payload = {
        "grade": grade,
        "topic": topic,
        "reviewer_feedback": feedback,
    }

    try:
        draft2_result = generator_agent.generate(generate_payload)
    except Exception as exc:
        state.errors.append(f"Refinement generation call failed: {exc}")
        return state

    raw_gen = draft2_result.get("raw")
    if isinstance(raw_gen, str):
        state.raw_outputs["generator2"] = raw_gen

    if not draft2_result.get("ok"):
        state.errors.extend(_as_error_list(draft2_result.get("errors")))
        return state

    draft2_data = draft2_result.get("data")
    if not isinstance(draft2_data, dict):
        state.errors.append("Refinement generation returned invalid data.")
        return state

    state.draft2 = draft2_data

    review_payload = {
        "grade": grade,
        "content": state.draft2,
    }

    try:
        review2_result = reviewer_agent.review(review_payload)
    except Exception as exc:
        state.errors.append(f"Second review call failed: {exc}")
        return state

    raw_rev = review2_result.get("raw")
    if isinstance(raw_rev, str):
        state.raw_outputs["reviewer2"] = raw_rev

    if not review2_result.get("ok"):
        state.errors.extend(_as_error_list(review2_result.get("errors")))
        return state

    review2_data = review2_result.get("data")
    if not isinstance(review2_data, dict):
        state.errors.append("Second review returned invalid data.")
        return state

    state.review2 = review2_data
    return state


def _as_error_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if value is None:
        return []
    return [str(value)]
