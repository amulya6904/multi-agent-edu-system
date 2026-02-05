import json
import sys
from pathlib import Path

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.run_pipeline import run_pipeline


def _status_badge(label: str, value: str, ok: bool) -> None:
    color = "green" if ok else "red"
    st.markdown(f"**{label}:** :{color}[{value}]")


def _init_ui_state() -> None:
    if "pipeline_state" not in st.session_state:
        st.session_state["pipeline_state"] = None
    if "quiz_content" not in st.session_state:
        st.session_state["quiz_content"] = None
    if "quiz_answers" not in st.session_state:
        st.session_state["quiz_answers"] = {}
    if "quiz_correctness" not in st.session_state:
        st.session_state["quiz_correctness"] = {}
    if "show_results" not in st.session_state:
        st.session_state["show_results"] = False
    if "quiz_score" not in st.session_state:
        st.session_state["quiz_score"] = 0


def _parse_draft_content(draft: object) -> dict | None:
    if isinstance(draft, dict):
        return draft
    if isinstance(draft, str):
        try:
            parsed = json.loads(draft)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


def _clear_mcq_widget_state() -> None:
    for key in list(st.session_state.keys()):
        if key.startswith("mcq_"):
            st.session_state.pop(key, None)


def _reset_quiz_progress() -> None:
    st.session_state["quiz_answers"] = {}
    st.session_state["quiz_correctness"] = {}
    st.session_state["show_results"] = False
    st.session_state["quiz_score"] = 0
    _clear_mcq_widget_state()


def _store_quiz_content(content: dict) -> None:
    st.session_state["quiz_content"] = content
    _reset_quiz_progress()


def _render_generator_preview(draft: object) -> None:
    content = _parse_draft_content(draft)
    if content is None:
        st.info("Draft content is unavailable or invalid.")
        return

    explanation = content.get("explanation")
    mcqs = content.get("mcqs")

    with st.container():
        st.subheader("Explanation")
        if isinstance(explanation, str) and explanation.strip():
            st.write(explanation)
        else:
            st.info("No explanation available.")
        st.divider()

    with st.container():
        st.subheader("MCQs")
        if not isinstance(mcqs, list) or not mcqs:
            st.info("No MCQs available.")
            return

        letters = ["A", "B", "C", "D"]
        for i, mcq in enumerate(mcqs, start=1):
            if not isinstance(mcq, dict):
                continue
            question = mcq.get("question", "")
            options = mcq.get("options", [])
            answer = mcq.get("answer", "")

            st.write(f"Q{i}. {question}")
            st.divider()
            if isinstance(options, list):
                for idx, option in enumerate(options[:4]):
                    label = letters[idx]
                    st.write(f"- {label}. {option}")
            st.write(f"Answer: {answer}")
            st.divider()


def _render_quiz() -> None:
    content = st.session_state.get("quiz_content")
    if not isinstance(content, dict):
        st.info("No draft generated.")
        return

    explanation = content.get("explanation")
    mcqs = content.get("mcqs")

    with st.container():
        st.subheader("Explanation")
        if isinstance(explanation, str) and explanation.strip():
            st.write(explanation)
        else:
            st.info("No explanation available.")
        st.divider()

    with st.container():
        st.subheader("MCQs")
        if not isinstance(mcqs, list) or not mcqs:
            st.info("No MCQs available.")
            return

        letters = ["A", "B", "C", "D"]

        for i, mcq in enumerate(mcqs):
            if not isinstance(mcq, dict):
                continue

            question = mcq.get("question", "")
            options = mcq.get("options", [])
            answer = mcq.get("answer", "")

            st.write(f"Q{i + 1}. {question}")

            if not isinstance(options, list) or len(options) < 4:
                st.info("Options are unavailable for this question.")
                st.divider()
                continue

            option_map = {letters[idx]: str(options[idx]) for idx in range(4)}
            saved_answer = st.session_state["quiz_answers"].get(i)
            default_index = letters.index(saved_answer) if saved_answer in letters else None

            selected = st.radio(
                "Choose an option",
                options=letters,
                index=default_index,
                key=f"mcq_{i}",
                format_func=lambda letter, mapping=option_map: f"{letter}. {mapping[letter]}",
            )

            if selected:
                st.session_state["quiz_answers"][i] = selected
                is_correct = selected == answer
                st.session_state["quiz_correctness"][i] = is_correct
                st.write("Correct." if is_correct else "Wrong.")
            else:
                st.caption("Select an option to check your answer.")

            st.divider()

    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button("Submit Quiz"):
            total = len(mcqs) if isinstance(mcqs, list) else 0
            score = sum(1 for idx in range(total) if st.session_state["quiz_correctness"].get(idx) is True)
            st.session_state["quiz_score"] = score
            st.session_state["show_results"] = True

    with action_col2:
        if st.button("Reset Quiz"):
            _reset_quiz_progress()
            st.rerun()

    if st.session_state.get("show_results"):
        score = st.session_state.get("quiz_score", 0)
        total = len(mcqs) if isinstance(mcqs, list) else 0
        st.write(f"Score: {score}/{total}")

        with st.container():
            st.subheader("Answer Key")
            for i, mcq in enumerate(mcqs, start=1):
                answer = mcq.get("answer") if isinstance(mcq, dict) else ""
                st.write(f"Q{i}: {answer}")


def main() -> None:
    st.set_page_config(page_title="Multi-Agent Edu Pipeline", layout="wide")
    _init_ui_state()
    st.title("Multi-Agent Educational Content Pipeline")

    col1, col2 = st.columns([1, 3])
    with col1:
        grade = st.selectbox("Grade", options=list(range(1, 13)), index=4)
    with col2:
        topic = st.text_input("Topic", placeholder="e.g., Fractions, Photosynthesis, Newton's Laws")

    run_clicked = st.button("Run", type="primary")

    if run_clicked:
        if not topic.strip():
            st.error("Please enter a topic before running the pipeline.")
        else:
            with st.spinner("Running pipeline..."):
                try:
                    state = run_pipeline(grade, topic.strip())
                    st.session_state["pipeline_state"] = state

                    parsed_draft = _parse_draft_content(state.draft1)
                    if parsed_draft is not None:
                        _store_quiz_content(parsed_draft)
                    else:
                        st.session_state["quiz_content"] = None
                        _reset_quiz_progress()
                except Exception as exc:
                    st.error(f"Pipeline execution failed: {exc}")

    state = st.session_state.get("pipeline_state")

    if state is None:
        with st.expander("Raw LLM Outputs (Debug)", expanded=False):
            st.write("No raw outputs captured.")
        return

    review1_status = (state.review1 or {}).get("status")
    _status_badge("Review 1", str(review1_status).upper() if review1_status else "UNKNOWN", review1_status == "pass")
    _status_badge("Refinement Triggered", "YES" if state.refined else "NO", state.refined)

    if state.errors:
        st.error("Errors were encountered during pipeline execution.")
        for err in state.errors:
            st.write(f"- {err}")

    st.subheader("Step 1: Generator Output (Draft 1)")
    _render_quiz()

    st.subheader("Step 2: Reviewer Feedback (Review 1)")
    if state.review1 is not None:
        st.json(state.review1)
    else:
        st.info("No review available.")

    if state.refined:
        st.subheader("Step 3: Refined Output (Draft 2)")
        if state.draft2 is not None:
            _render_generator_preview(state.draft2)
        else:
            st.info("Refinement was triggered, but no refined draft is available.")

    if state.review2 is not None:
        st.subheader("Step 4: Reviewer Feedback After Refinement (Review 2)")
        st.json(state.review2)

    with st.expander("Raw LLM Outputs (Debug)", expanded=False):
        if state.raw_outputs:
            for key, value in state.raw_outputs.items():
                st.markdown(f"**{key}**")
                st.code(value, language="text")
        else:
            st.write("No raw outputs captured.")


if __name__ == "__main__":
    main()
