"""
Pydantic schemas for API request/response validation.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------
class DebateTriggerRequest(BaseModel):
    """POST /api/debate/trigger"""
    ticker: str = Field(..., min_length=1, max_length=10, description="Stock ticker symbol")


class ChatRequest(BaseModel):
    """POST /api/chat"""
    ticker: str = Field(..., min_length=1, max_length=10, description="Stock ticker symbol")
    query: str = Field(..., min_length=1, description="User question about the ticker")


class ScanRequest(BaseModel):
    """POST /api/monitor/scan"""
    tickers: Optional[List[str]] = Field(
        default=None,
        description="Optional list of tickers to scan. Uses tracked tickers if omitted.",
    )


# ---------------------------------------------------------------------------
# Response Models
# ---------------------------------------------------------------------------
class QuoteResponse(BaseModel):
    ticker: str
    price: float
    change_pct: float
    volume: int
    high: float
    low: float
    prev_close: float
    candles: List[Dict[str, Any]]


class NewsResponse(BaseModel):
    ticker: str
    articles: List[Dict[str, Any]]
    count: int


class NewsIntelResponse(BaseModel):
    ticker: str
    summary: str
    event_type: str
    affected_tickers: List[str]
    severity_score: int


class SentimentResponse(BaseModel):
    ticker: str
    score: float
    velocity: float
    volume_social: int
    verdict: str


class ThesisResponse(BaseModel):
    thesis: str
    evidence: List[str]
    confidence_score: int
    time_horizon: str


class VerdictResponse(BaseModel):
    outcome: str
    recommended_action: str
    confidence: int
    reasoning: str
    uncertainty: str


class DebateResponse(BaseModel):
    ticker: str
    news: Dict[str, Any]
    sentiment: Dict[str, Any]
    bull: Dict[str, Any]
    bear: Dict[str, Any]
    verdict: Dict[str, Any]
    disclaimer: str = "AI-generated analysis for educational purposes only. Not financial advice."


class ChatResponse(BaseModel):
    ticker: str
    query: str
    response: str
    disclaimer: str = "AI-generated analysis for educational purposes only. Not financial advice."


class AlertResponse(BaseModel):
    id: int
    ticker: str
    timestamp: str
    trigger_type: str
    priority: Optional[str]
    z_score: Optional[float]
    primary_driver: Optional[str]
    news_summary: Optional[Dict[str, Any]]
    verdict: Optional[Dict[str, Any]]


class MonitorScanResponse(BaseModel):
    scanned: List[str]
    triggered: List[Dict[str, Any]]
    total_triggers: int


class AgentStatusResponse(BaseModel):
    agents: List[Dict[str, Any]]
