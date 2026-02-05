import logging

from src.agents.generator_agent import GeneratorAgent
from src.agents.reviewer_agent import ReviewerAgent
from src.pipeline.single_pass_refiner import run_single_pass_refinement
from src.pipeline.state import PipelineState


logger = logging.getLogger(__name__)


def run_pipeline(grade: int, topic: str) -> PipelineState:
    input_payload = {"grade": grade, "topic": topic}
    state = PipelineState(input_payload=input_payload)

    generator_agent = GeneratorAgent()
    reviewer_agent = ReviewerAgent()

    try:
        draft1_result = generator_agent.generate(input_payload)
    except Exception as exc:
        logger.exception("Generator stage failed unexpectedly")
        state.errors.append(f"Generator stage failed unexpectedly: {exc}")
        return state

    raw_generator1 = draft1_result.get("raw")
    if isinstance(raw_generator1, str):
        state.raw_outputs["generator1"] = raw_generator1

    if not draft1_result.get("ok"):
        state.errors.extend(_as_error_list(draft1_result.get("errors")))
        return state

    draft1_data = draft1_result.get("data")
    if not isinstance(draft1_data, dict):
        state.errors.append("Generator returned invalid draft data.")
        return state
    state.draft1 = draft1_data

    review_payload = {"grade": grade, "content": state.draft1}

    try:
        review1_result = reviewer_agent.review(review_payload)
    except Exception as exc:
        logger.exception("Reviewer stage failed unexpectedly")
        state.errors.append(f"Reviewer stage failed unexpectedly: {exc}")
        return state

    raw_reviewer1 = review1_result.get("raw")
    if isinstance(raw_reviewer1, str):
        state.raw_outputs["reviewer1"] = raw_reviewer1

    if not review1_result.get("ok"):
        state.errors.extend(_as_error_list(review1_result.get("errors")))
        return state

    review1_data = review1_result.get("data")
    if not isinstance(review1_data, dict):
        state.errors.append("Reviewer returned invalid review data.")
        return state
    state.review1 = review1_data

    if state.review1.get("status") == "fail":
        state = run_single_pass_refinement(state, generator_agent, reviewer_agent)

    return state


def _as_error_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if value is None:
        return []
    return [str(value)]
