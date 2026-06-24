import sys
import os
import streamlit as st
import plotly.graph_objects as go
from loguru import logger

# Ensure the project root is on sys.path so `backend.*` imports resolve
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.pipeline.ingestor import data_ingestor
from backend.pipeline.anomaly import anomaly_detector
from backend.agents.news_agent import news_intel_agent
from backend.agents.sentiment_agent import sentiment_agent
from backend.agents.bull_agent import bull_agent
from backend.agents.bear_agent import bear_agent
from backend.agents.judge_agent import judge_agent
from backend.agents.research_agent import research_agent

# ──────────────────────────────────────────────────────────────────────
# Page config (must be first Streamlit call)
# ──────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HiveMind | Autonomous Market Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────
# Premium dark-theme CSS
# ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    /* Metric cards */
    .metric-card {
        background: linear-gradient(145deg, rgba(22,27,34,0.9), rgba(13,17,23,0.95));
        border: 1px solid rgba(48,54,61,0.6);
        padding: 22px 16px;
        border-radius: 12px;
        text-align: center;
        transition: transform 0.2s ease, border-color 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        border-color: #58a6ff;
        box-shadow: 0 8px 24px rgba(88,166,255,0.08);
    }

    /* Debate boxes */
    .debate-box {
        padding: 24px;
        border-radius: 12px;
        margin: 10px 0;
        border-top: 4px solid;
    }
    .bull-box {
        background: rgba(46,160,67,0.06);
        border-color: #2ea043;
        border-left: 1px solid rgba(46,160,67,0.15);
        border-right: 1px solid rgba(46,160,67,0.15);
        border-bottom: 1px solid rgba(46,160,67,0.15);
    }
    .bear-box {
        background: rgba(248,81,73,0.06);
        border-color: #f85149;
        border-left: 1px solid rgba(248,81,73,0.15);
        border-right: 1px solid rgba(248,81,73,0.15);
        border-bottom: 1px solid rgba(248,81,73,0.15);
    }
    .judge-box {
        background: rgba(56,139,253,0.06);
        border: 1px solid rgba(56,139,253,0.2);
        border-top: 4px solid #388bfd;
        padding: 24px;
        border-radius: 12px;
        margin: 15px 0;
    }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────────────────────────────
st.sidebar.markdown(
    "<h2 style='text-align:center; color:#58a6ff;'>🧠 HiveMind</h2>",
    unsafe_allow_html=True,
)
st.sidebar.markdown(
    "<p style='text-align:center; font-size:0.85em; opacity:0.6;'>Autonomous Financial Intelligence</p>",
    unsafe_allow_html=True,
)
st.sidebar.divider()

ticker_input = st.sidebar.text_input("📊 Stock Ticker", value="NVDA").strip().upper()
timeframe = st.sidebar.selectbox("📅 Historical Range", ["1mo", "3mo", "6mo", "1y"])

st.sidebar.divider()
st.sidebar.info(
    "🤖 **Mode:** Simulation layer active. "
    "Paste real API keys into `.env` to switch to live mode."
)

# ──────────────────────────────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────────────────────────────
st.markdown(
    "<h1 style='color:#fff; margin-bottom:0;'>HiveMind Market Intelligence</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    f"<p style='color:#8b949e; font-size:1.1em;'>"
    f"Real-time agentic analysis for <b style='color:#58a6ff;'>${ticker_input}</b></p>",
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────────────
# Fetch price data
# ──────────────────────────────────────────────────────────────────────
candles = data_ingestor.get_historical_prices(ticker_input, period=timeframe)

if not candles:
    st.error(f"Could not load market data for **{ticker_input}**. Please check the ticker symbol.")
    st.stop()

dates = [c["date"] for c in candles]
closes = [c["close"] for c in candles]

# ──────────────────────────────────────────────────────────────────────
# Price chart
# ──────────────────────────────────────────────────────────────────────
fig = go.Figure()
fig.add_trace(go.Scatter(
    x=dates, y=closes, name="Close",
    line=dict(color="#58a6ff", width=2.5),
    fill="tozeroy",
    fillcolor="rgba(88,166,255,0.06)",
))
fig.update_layout(
    title=dict(text=f"${ticker_input} — Price History", font=dict(color="#c9d1d9")),
    template="plotly_dark",
    plot_bgcolor="#0d1117",
    paper_bgcolor="#0d1117",
    xaxis_rangeslider_visible=False,
    height=340,
    margin=dict(l=20, r=20, t=50, b=20),
    yaxis=dict(gridcolor="rgba(48,54,61,0.4)"),
    xaxis=dict(gridcolor="rgba(48,54,61,0.4)"),
)
st.plotly_chart(fig, use_container_width=True)

# ──────────────────────────────────────────────────────────────────────
# Live signal cards
# ──────────────────────────────────────────────────────────────────────
sentiment_data = sentiment_agent.evaluate_sentiment(ticker_input)

# Calculate price change and z-score
price_pct = ((closes[-1] - closes[-2]) / closes[-2]) * 100.0 if len(closes) >= 2 else 0.0
prices_baseline = []
for i in range(1, len(candles) - 1):
    prev_c = candles[i - 1]["close"]
    curr_c = candles[i]["close"]
    if prev_c:
        prices_baseline.append(((curr_c - prev_c) / prev_c) * 100.0)
is_anomaly, z_val = anomaly_detector.calculate_z_score(price_pct, prices_baseline)

st.markdown("### 📈 Live Signal Registry")
c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(f"""
    <div class="metric-card">
        <h4 style="margin:0; opacity:0.7;">Latest Close</h4>
        <h2 style="color:#fff; margin:10px 0;">${closes[-1]:,.2f}</h2>
        <p style="margin:0; font-size:0.85em; opacity:0.5;">{ticker_input}</p>
    </div>""", unsafe_allow_html=True)

with c2:
    pct_color = "#2ea043" if price_pct >= 0 else "#f85149"
    st.markdown(f"""
    <div class="metric-card">
        <h4 style="margin:0; opacity:0.7;">Day Change</h4>
        <h2 style="color:{pct_color}; margin:10px 0;">{price_pct:+.2f}%</h2>
        <p style="margin:0; font-size:0.85em; opacity:0.5;">vs previous close</p>
    </div>""", unsafe_allow_html=True)

with c3:
    s_color = "#2ea043" if sentiment_data["score"] > 0 else "#f85149" if sentiment_data["score"] < 0 else "#8b949e"
    st.markdown(f"""
    <div class="metric-card">
        <h4 style="margin:0; opacity:0.7;">Social Sentiment</h4>
        <h2 style="color:{s_color}; margin:10px 0;">{sentiment_data['score']:+.2f}</h2>
        <p style="margin:0; font-size:0.85em; opacity:0.5;">Velocity: {sentiment_data['velocity']:+.3f}</p>
    </div>""", unsafe_allow_html=True)

with c4:
    z_color = "#f85149" if is_anomaly else "#2ea043"
    z_label = "⚠️ ANOMALY" if is_anomaly else "✓ Normal"
    st.markdown(f"""
    <div class="metric-card">
        <h4 style="margin:0; opacity:0.7;">Z-Score</h4>
        <h2 style="color:{z_color}; margin:10px 0;">{z_val:+.2f}</h2>
        <p style="margin:0; font-size:0.85em; opacity:0.5;">{z_label}</p>
    </div>""", unsafe_allow_html=True)

st.divider()

# ──────────────────────────────────────────────────────────────────────
# Multi-Agent Debate Arena
# ──────────────────────────────────────────────────────────────────────
st.markdown("### ⚔️ AI Multi-Agent Debate Arena")
st.write(
    "Trigger the independent analyst agents to ingest breaking news, "
    "draft Bull vs Bear arguments, and let the Judge synthesise a calibrated verdict."
)

if st.button("⚡ Run Multi-Agent Analysis", type="primary"):
    with st.spinner("Orchestrating agents — ingesting, reasoning, debating …"):
        # Step 1 — News
        news_report = news_intel_agent.analyze_event(ticker_input)
        # Step 2 — Independent theses
        bull_thesis = bull_agent.formulate_thesis(ticker_input, news_report.get("summary", ""))
        bear_thesis = bear_agent.formulate_thesis(ticker_input, news_report.get("summary", ""))
        # Step 3 — Judge
        verdict = judge_agent.evaluate_debate(ticker_input, bull_thesis, bear_thesis)

    # News summary
    st.info(
        f"📰 **Event Summary:** {news_report.get('summary', 'N/A')}  \n"
        f"*Type: {news_report.get('event_type', '?')} — "
        f"Severity: {news_report.get('severity_score', '?')}/10*"
    )

    # Side-by-side debate
    col_bull, col_bear = st.columns(2)

    with col_bull:
        evidence_items = "".join(f"<li>{e}</li>" for e in bull_thesis.get("evidence", []))
        st.markdown(f"""
        <div class="debate-box bull-box">
            <h3 style="color:#2ea043; margin-top:0;">🐂 Bull Thesis</h3>
            <p style="font-size:1.05em; font-style:italic;">"{bull_thesis.get('thesis', '')}"</p>
            <hr style="border-color:rgba(46,160,67,0.2);"/>
            <h4>Evidence</h4>
            <ul>{evidence_items}</ul>
            <p style="margin-top:18px; font-weight:600;">
                Confidence: <span style="color:#2ea043; font-size:1.15em;">{bull_thesis.get('confidence_score', '?')}%</span>
                &nbsp;|&nbsp; Horizon: {bull_thesis.get('time_horizon', '?')}
            </p>
        </div>""", unsafe_allow_html=True)

    with col_bear:
        risk_items = "".join(f"<li>{e}</li>" for e in bear_thesis.get("evidence", []))
        st.markdown(f"""
        <div class="debate-box bear-box">
            <h3 style="color:#f85149; margin-top:0;">🐻 Bear Thesis</h3>
            <p style="font-size:1.05em; font-style:italic;">"{bear_thesis.get('thesis', '')}"</p>
            <hr style="border-color:rgba(248,81,73,0.2);"/>
            <h4>Risks</h4>
            <ul>{risk_items}</ul>
            <p style="margin-top:18px; font-weight:600;">
                Confidence: <span style="color:#f85149; font-size:1.15em;">{bear_thesis.get('confidence_score', '?')}%</span>
                &nbsp;|&nbsp; Horizon: {bear_thesis.get('time_horizon', '?')}
            </p>
        </div>""", unsafe_allow_html=True)

    # Judge verdict
    outcome = verdict.get("outcome", "Neutral")
    o_color = "#2ea043" if "bull" in outcome.lower() else "#f85149" if "bear" in outcome.lower() else "#8b949e"
    action = verdict.get("recommended_action", "watch").upper()
    st.markdown(f"""
    <div class="judge-box">
        <h3 style="color:#388bfd; margin-top:0; border-bottom:2px solid #388bfd; display:inline-block; padding-bottom:4px;">
            ⚖️ Judge Verdict
        </h3>
        <h2 style="color:{o_color}; margin:14px 0;">
            {outcome} &nbsp;→&nbsp; {action}
        </h2>
        <p style="font-size:1.1em; line-height:1.6; color:#e6edf3;">
            <b>Reasoning:</b> {verdict.get('reasoning', 'N/A')}
        </p>
        <p style="font-size:0.95em; opacity:0.75; color:#f85149; margin-top:14px;">
            ⚠️ <b>Uncertainty:</b> {verdict.get('uncertainty', 'N/A')}
        </p>
        <p style="font-size:0.8em; opacity:0.4; margin-top:18px; text-align:right;">
            Synthesised via Gemini 1.5 Flash · Confidence: {verdict.get('confidence', '?')}%
        </p>
    </div>""", unsafe_allow_html=True)

st.divider()

# ──────────────────────────────────────────────────────────────────────
# RAG Chat
# ──────────────────────────────────────────────────────────────────────
st.markdown("### 💬 Research Agent (RAG Chat)")
st.write(f"Ask questions about **${ticker_input}** — answers are grounded in real financial data with inline citations.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_query := st.chat_input(f"e.g. What's driving {ticker_input}'s recent move?"):
    with st.chat_message("user"):
        st.markdown(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})

    with st.spinner("Searching vector DB & reasoning …"):
        try:
            # Ensure vector store has data for this ticker
            news_intel_agent.analyze_event(ticker_input)
            response = research_agent.ask(ticker_input, user_query)

            with st.chat_message("assistant"):
                st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
        except Exception as e:
            st.error(f"Research agent error: {e}")
