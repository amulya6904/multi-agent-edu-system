# Multi-Agent Educational Content Pipeline

## Overview
This project implements a multi-agent AI workflow to generate and quality-check educational content for a given grade and topic.

The system produces structured, schema-validated JSON output containing:
- A concept explanation
- Multiple-choice questions (MCQs)

That output is then evaluated by a separate reviewer agent.

A multi-agent design is used to clearly separate responsibilities:
- The **Generator Agent** focuses on content creation.
- The **Reviewer Agent** focuses on quality assurance and validation.

This separation improves reliability, debuggability, and alignment with real-world AI system design.

## System Architecture
### Generator Agent
The Generator Agent receives structured input:
- `grade`
- `topic`
- Optional `reviewer_feedback`

It produces deterministic JSON output containing:
- A grade-appropriate explanation
- Exactly five MCQs, each with:
  - `question`
  - Four `options`
  - A fixed `answer` key

All outputs are parsed and validated against a strict JSON schema before entering the pipeline.

### Reviewer Agent
The Reviewer Agent evaluates the Generator output and returns strict JSON with:
- `status`: `pass` or `fail`
- `feedback`: a list of actionable issues (empty if passed)

The reviewer checks for:
- Grade-appropriate language
- Conceptual correctness
- Structural validity
- Coverage completeness

Reviewer output is also schema-validated to ensure predictable downstream behavior.

### Single-Pass Refinement Logic
If the first review fails, the pipeline performs exactly one refinement pass:
1. Reviewer feedback is sent back to the Generator Agent.
2. The Generator fixes only the identified issues.
3. A second review may be performed.

No unbounded retries are allowed, keeping execution deterministic and controlled.

### Pipeline Orchestration
The pipeline coordinates the following steps:
1. Generate draft (`Draft 1`)
2. Review draft (`Review 1`)
3. Optional refinement (`Draft 2`)
4. Optional second review (`Review 2`)

All intermediate artifacts, statuses, and errors are stored in a UI-friendly pipeline state, making execution transparent and debuggable.

## LLM Execution Modes (Live vs Mock)
The system supports two execution modes controlled via an environment variable:

### Live mode (`LLM_MODE=live`)
Uses a real LLM API for dynamic content generation.

### Mock mode (`LLM_MODE=mock`)
Returns deterministic, schema-compliant outputs for testing, UI development, and evaluation without external dependencies.

Mock mode is intentionally included to ensure:
- Deterministic output structure
- Reliable schema validation
- Offline and cost-free execution
- Consistent behavior during evaluation

Switching modes does not change pipeline logic, agent responsibilities, or UI behavior.

## Alignment with Assignment Expectations
### Language must match the grade
- Generator Agent is prompted with grade context.
- Reviewer explicitly checks age appropriateness.

### Concepts must be correct
- Reviewer Agent validates conceptual accuracy.
- Incorrect outputs trigger structured feedback and refinement.

### Output must be deterministic in structure
- Strict JSON schemas are enforced at every agent boundary.
- Fixed keys, required fields, and bounded refinement logic are applied.
- Optional mock mode guarantees repeatable structure.

## User Interface
A Streamlit-based UI runs the pipeline and visualizes each step.

After entering grade and topic and clicking **Run**, the UI shows:
1. Step 1: Generator Output (`Draft 1`)
2. Step 2: Reviewer Feedback (`Review 1`)
3. Step 3: Refined Output (`Draft 2`) (only if needed)
4. Step 4: Reviewer Feedback After Refinement (if applicable)

The UI also exposes:
- Execution status indicators
- Pipeline errors
- Raw LLM outputs in a debug panel for full transparency

## How to Run the Project
Python version: **3.10+**

Install dependencies:
```bash
pip install -r requirements.txt
```

Set environment variables:

Windows (PowerShell):
```powershell
setx OPENAI_API_KEY "your_api_key_here"
setx LLM_MODE "live"   # or "mock"
```

macOS/Linux:
```bash
export OPENAI_API_KEY="your_api_key_here"
export LLM_MODE="live"   # or "mock"
```

Run the Streamlit app:
```bash
streamlit run src/ui/app.py
```

## Design Decisions
- Multi-agent separation: isolates generation from evaluation
- Strict schema enforcement: prevents malformed outputs
- Single-pass refinement: bounded, predictable control flow
- Prompt-driven behavior: easier auditing and modification
- Mock mode support: enables deterministic testing and evaluation

## Notes
Because LLM outputs are probabilistic, this system emphasizes schema validation, explicit review logic, and bounded execution to guarantee deterministic structure and predictable behavior, satisfying both academic and engineering requirements.
