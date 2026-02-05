from src.pipeline.run_pipeline import run_pipeline


def main() -> None:
    grade = 5
    topic = "Fractions"

    state = run_pipeline(grade, topic)

    final_review = state.review2 if state.review2 is not None else state.review1
    status = (final_review or {}).get("status", "unknown")

    print(f"Grade: {grade}")
    print(f"Topic: {topic}")
    print(f"Review status: {str(status).upper()}")
    print(f"Refinement triggered: {'YES' if state.refined else 'NO'}")

    if state.errors:
        print("Errors:")
        for err in state.errors:
            print(f"- {err}")


if __name__ == "__main__":
    main()
