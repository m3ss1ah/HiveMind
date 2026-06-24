import json
from typing import Dict, Any

from loguru import logger

from backend.llm.gemini_client import gemini_client
from backend.llm.prompts import JUDGE_AGENT_PROMPT


class JudgeAgent:
    """
    Evaluates independent Bull and Bear arguments, then produces a calibrated
    verdict using Gemini 1.5 Flash (chosen for its large context window).
    """

    def evaluate_debate(
        self,
        ticker: str,
        bull_thesis: Dict[str, Any],
        bear_thesis: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Synthesise a final verdict from the debate."""
        ticker = ticker.upper()
        logger.info(f"JudgeAgent synthesising verdict for {ticker} …")

        # Format both sides
        debate = f"""Ticker: {ticker}

━━━ BULL ARGUMENT ━━━
Thesis     : {bull_thesis.get('thesis', 'N/A')}
Evidence   : {json.dumps(bull_thesis.get('evidence', []))}
Confidence : {bull_thesis.get('confidence_score', '?')}%
Horizon    : {bull_thesis.get('time_horizon', '?')}

━━━ BEAR ARGUMENT ━━━
Thesis     : {bear_thesis.get('thesis', 'N/A')}
Evidence   : {json.dumps(bear_thesis.get('evidence', []))}
Confidence : {bear_thesis.get('confidence_score', '?')}%
Horizon    : {bear_thesis.get('time_horizon', '?')}
"""

        instruction = f"""Evaluate the debate above for {ticker}.

Score each side on evidence quality, logical consistency, and data recency.
Return a structured JSON verdict:
{{
  "outcome": "Bullish / Bearish / Neutral / Volatile",
  "recommended_action": "watch / investigate / ignore",
  "confidence": 75,
  "reasoning": "3-4 balanced sentences synthesising the arguments.",
  "uncertainty": "What data is missing or volatile that limits confidence."
}}
"""

        response = gemini_client.get_completion(
            system_prompt=JUDGE_AGENT_PROMPT,
            user_prompt=debate + "\n\n" + instruction,
            response_format="json",
        )

        try:
            return json.loads(response)
        except (json.JSONDecodeError, TypeError) as e:
            logger.error(f"Judge Agent JSON parse failed: {e}")
            return {
                "outcome": "Neutral",
                "recommended_action": "watch",
                "confidence": 50,
                "reasoning": (
                    "The debate points remain balanced with no clear directional catalyst. "
                    "Further data is needed before a higher-conviction call can be made."
                ),
                "uncertainty": "Upcoming quarterly earnings timeline and macro interest-rate trajectory.",
            }


judge_agent = JudgeAgent()
