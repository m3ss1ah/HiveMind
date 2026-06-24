import json
from loguru import logger
from groq import Groq
from backend.config import settings


class GroqClient:
    """Wrapper around the Groq API with automatic mock fallback."""

    def __init__(self):
        self.is_mock = settings.is_placeholder("GROQ_API_KEY")
        self.client = None

        if self.is_mock:
            logger.warning("Groq API Key is a placeholder — running in simulation mode.")
        else:
            try:
                self.client = Groq(api_key=settings.GROQ_API_KEY)
                logger.info("GroqClient initialised successfully.")
            except Exception as e:
                logger.error(f"Failed to initialise Groq client: {e}. Falling back to simulation.")
                self.is_mock = True

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------
    def get_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "llama-3.3-70b-versatile",
        response_format: str = "text",
    ) -> str:
        """
        Return an LLM completion.  Falls back to context-aware mock data
        when no valid API key is available.
        """
        if self.is_mock:
            logger.info(f"[MOCK·GROQ] model={model}  format={response_format}")
            return self._mock(system_prompt, user_prompt, response_format)

        try:
            kwargs: dict = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.4,
                "max_tokens": 2048,
            }
            if response_format == "json":
                kwargs["response_format"] = {"type": "json_object"}

            completion = self.client.chat.completions.create(**kwargs)
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API error: {e}. Falling back to mock.")
            return self._mock(system_prompt, user_prompt, response_format)

    # ------------------------------------------------------------------
    # Mock response generator
    # ------------------------------------------------------------------
    def _mock(self, system_prompt: str, user_prompt: str, fmt: str) -> str:
        sp = system_prompt.lower()
        up = user_prompt.lower()

        if "bear" in sp and "bull" not in sp.replace("bullish mitigations", ""):
            # Matches BEAR_AGENT_PROMPT (contains "bear", we ignore "bullish mitigations")
            data = {
                "thesis": "Valuation premium leaves no margin for error amidst intensifying regulatory and concentration risks.",
                "evidence": [
                    "Top-3 hyperscalers represent 42% of revenue — customer concentration is extreme.",
                    "Multiple antitrust investigations pose material mid-term operational risk.",
                    "Inventory build suggests potential channel-stuffing ahead of demand normalisation.",
                ],
                "confidence_score": 65,
                "time_horizon": "6-12 months",
            }
        elif "bull" in sp:
            # Matches BULL_AGENT_PROMPT
            data = {
                "thesis": "Strong pricing power and supply-chain efficiency are offsetting macro headwinds. Data-centre revenue accelerated sequentially, signalling durable structural demand.",
                "evidence": [
                    "Q1 gross margins expanded 120 bps via hardware cost optimisation.",
                    "Aggressive capex signals robust backlog demand through late FY26.",
                    "Cloud hyperscaler partnerships deepening with multi-year commitments.",
                ],
                "confidence_score": 78,
                "time_horizon": "12-18 months",
            }
        elif "news" in sp:
            data = {
                "summary": "The firm announced a major hardware supply agreement with global data centres, alongside mixed forward-quarter margin guidance.",
                "event_type": "Partnership / Product Launch",
                "affected_tickers": ["NVDA", "MSFT", "AMD"],
                "severity_score": 7,
            }
        else:
            return (
                "Based on the available context [Source: MarketWatch, 2026-05-17]: "
                "the firm exhibits steady top-line expansion, but margins face modest pressure "
                "from rising input costs. Analysts remain divided on the outlook.\n\n"
                "*Disclaimer: AI-generated analysis for educational purposes only. Not financial advice.*"
            )

        return json.dumps(data, indent=2) if fmt == "json" else json.dumps(data)


groq_client = GroqClient()
