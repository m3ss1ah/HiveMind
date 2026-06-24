import json
import hashlib
from typing import List
from loguru import logger
import google.generativeai as genai
from backend.config import settings

# Embedding dimension used by models/text-embedding-004
EMBEDDING_DIM = 768


class GeminiClient:
    """Wrapper around the Google Gemini API with automatic mock fallback."""

    def __init__(self):
        self.is_mock = settings.is_placeholder("GEMINI_API_KEY")
        if self.is_mock:
            logger.warning("Gemini API Key is a placeholder — running in simulation mode.")
        else:
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                logger.info("GeminiClient initialised successfully.")
            except Exception as e:
                logger.error(f"Failed to initialise Gemini client: {e}. Falling back to simulation.")
                self.is_mock = True

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------
    def get_embedding(self, text: str) -> List[float]:
        """
        Return a 768-dimension embedding vector.
        In mock mode, produces a deterministic vector derived from the text hash
        so that identical inputs always yield identical vectors.
        """
        if self.is_mock:
            return self._deterministic_vector(text)

        try:
            response = genai.embed_content(
                model="models/gemini-embedding-001",
                content=text,
                task_type="retrieval_document",
                output_dimensionality=EMBEDDING_DIM
            )
            return response["embedding"]
        except Exception as e:
            logger.error(f"Gemini embedding error: {e}. Using deterministic mock vector.")
            return self._deterministic_vector(text)

    # ------------------------------------------------------------------
    # Chat completions
    # ------------------------------------------------------------------
    def get_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: str = "text",
    ) -> str:
        """Return a text or JSON completion from Gemini 1.5 Flash."""
        if self.is_mock:
            logger.info("[MOCK·GEMINI] Generating simulated response...")
            return self._mock(system_prompt, response_format)

        try:
            model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=system_prompt,
            )
            gen_config = {}
            if response_format == "json":
                gen_config["response_mime_type"] = "application/json"

            response = model.generate_content(user_prompt, generation_config=gen_config)
            return response.text
        except Exception as e:
            logger.error(f"Gemini completion error: {e}. Falling back to mock.")
            return self._mock(system_prompt, response_format)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _deterministic_vector(text: str) -> List[float]:
        """
        Hash the text with SHA-256 and expand the digest bytes into a
        reproducible float vector of length EMBEDDING_DIM.
        This guarantees identical texts always map to the same point.
        """
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        # Repeat digest bytes until we have enough for EMBEDDING_DIM floats
        extended = (digest * ((EMBEDDING_DIM // len(digest)) + 2))[:EMBEDDING_DIM]
        return [(b / 255.0) * 2 - 1 for b in extended]  # normalise to [-1, 1]

    @staticmethod
    def _mock(system_prompt: str, fmt: str) -> str:
        sp = system_prompt.lower()

        if "judge" in sp or "verdict" in sp:
            data = {
                "outcome": "Neutral-to-Bullish (Short Term)",
                "recommended_action": "watch",
                "confidence": 72,
                "reasoning": (
                    "The Bull case on structural data-centre demand carries solid factual evidence. "
                    "However, the Bear's regulatory-pressure warning is equally relevant. "
                    "Immediate momentum is positive, but mid-term risk warrants observation."
                ),
                "uncertainty": (
                    "Legislative chip-restriction timeline and supply-delivery pacing "
                    "over the next quarter remain highly uncertain."
                ),
            }
            return json.dumps(data, indent=2) if fmt == "json" else json.dumps(data)

        return (
            "Simulated Gemini 1.5 Flash response. "
            "Configure GEMINI_API_KEY in `.env` to activate live models."
        )


gemini_client = GeminiClient()
