from typing import List
from backend.llm.gemini_client import gemini_client

class FinancialEmbedder:
    @staticmethod
    def embed_text(text: str) -> List[float]:
        """
        Embeds standard query or document chunks using Gemini embedding model.
        Returns a list of 768 float dimensions.
        """
        # Strip text to ensure cleanliness
        clean_text = text.strip()
        if not clean_text:
            # Fallback for empty texts
            return [0.0] * 768
            
        return gemini_client.get_embedding(clean_text)

financial_embedder = FinancialEmbedder()
