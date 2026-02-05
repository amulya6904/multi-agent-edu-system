import json
import logging
import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()
logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self._model = model
        self._client: OpenAI | None = None

    def generate_text(self, system_prompt: str, user_message: str) -> str:
        mode = os.getenv("LLM_MODE", "live").lower()

        if mode == "mock":
            sys_lower = (system_prompt or "").lower()
            user_lower = (user_message or "").lower()

            is_reviewer = (
                ("status" in sys_lower and "feedback" in sys_lower)
                or ("review" in sys_lower)
                or ('"explanation"' in user_lower and '"mcqs"' in user_lower)
                or ("explanation" in user_lower and "mcqs" in user_lower and "grade" in user_lower)
            )

            if is_reviewer:
                return json.dumps({"status": "pass", "feedback": []}, ensure_ascii=False)

            mock_content = {
                "explanation": (
                    "Photosynthesis is the process plants use to make their own food. Plants take in sunlight, "
                    "water from the soil, and carbon dioxide from the air. Using sunlight, they make sugar (food) "
                    "and release oxygen. This happens mostly in the leaves, where a green pigment called chlorophyll "
                    "helps capture sunlight."
                ),
                "mcqs": [
                    {
                        "question": "What is photosynthesis?",
                        "options": ["A process plants use to make food", "A way animals breathe", "A type of rainfall", "A kind of soil"],
                        "answer": "A"
                    },
                    {
                        "question": "Which gas do plants take in for photosynthesis?",
                        "options": ["Oxygen", "Carbon dioxide", "Nitrogen", "Helium"],
                        "answer": "B"
                    },
                    {
                        "question": "What do plants release during photosynthesis?",
                        "options": ["Carbon dioxide", "Smoke", "Oxygen", "Salt"],
                        "answer": "C"
                    },
                    {
                        "question": "What helps plants capture sunlight?",
                        "options": ["Roots", "Chlorophyll", "Bark", "Stems"],
                        "answer": "B"
                    },
                    {
                        "question": "Which three things are needed for photosynthesis?",
                        "options": ["Sunlight, water, carbon dioxide", "Water, oxygen, sand", "Heat, sugar, oxygen", "Soil, rocks, wind"],
                        "answer": "A"
                    }
                ]
            }
            return json.dumps(mock_content, ensure_ascii=False)

        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
            )
            content = response.choices[0].message.content
            return content if content is not None else ""
        except Exception as exc:
            logger.exception("LLM API call failed")
            raise RuntimeError(f"LLM API call failed: {exc}") from exc

    def _get_client(self) -> OpenAI:
        if self._client is None:
            api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
            if not api_key:
                raise RuntimeError("Missing OPENAI_API_KEY environment variable.")
            self._client = OpenAI(api_key=api_key)
        return self._client
