# 🧠 HiveMind 

**An Autonomous, Multi-Agent Financial Intelligence Platform**

HiveMind is a locally-hosted, agentic AI platform designed to watch live markets, detect statistical anomalies, orchestrate adversarial analyst debates, and synthesize institutional-grade financial insights using RAG. 

Built with a highly resilient architecture, it features a stunning Modern Glassmorphic dashboard and falls back to local simulation if Docker or APIs are offline, ensuring a zero-friction developer experience.

---

## ✨ Core Features

### ⚔️ Adversarial Multi-Agent Debate
Traditional financial AI suffers from hallucination and "yes-man" bias. HiveMind solves this by pitting agents against each other:
*   **The Bull Agent:** Scours ingested market news to build a hyper-focused, aggressively optimistic thesis, citing positive momentum and technical breakouts.
*   **The Bear Agent:** Independently parses the exact same data to build a ruthless risk thesis, highlighting macroeconomic headwinds and fundamental weaknesses.
*   **The Judge Agent:** An impartial referee that synthesizes the Bull and Bear arguments, resolving logical inconsistencies to output a final, calibrated verdict (`BUY`, `HOLD`, `SELL`) with a quantifiable uncertainty score.

### 📚 Grounded Financial RAG (Retrieval-Augmented Generation)
Say goodbye to hallucinated financial data. The **Research Agent** strictly answers queries based on live, ingested news articles stored in the **Qdrant Vector Database**. 
*   **Zero Hallucination:** If the data isn't in the vector store, the agent explicitly refuses to guess.
*   **In-Line Citations:** Every claim is backed by a direct source citation, providing a clear audit trail for financial analysts.

### 📊 Real-Time Anomaly Detection
The **Market Monitor** continuously ingests live price and volume data.
*   **Rolling Z-Scores:** It computes dynamic Z-scores to detect statistical deviations from the mean.
*   **Event Triggering:** When a stock breaches standard deviation thresholds, it automatically triggers the News Intelligence agent to scrape the web and figure out *why* the anomaly is occurring.

### 💎 Premium Glassmorphic UI
The frontend is a bespoke **Next.js + Tailwind CSS** application designed to mimic institutional FinTech terminals.
*   **Dynamic Data Feeds:** Real-time price strips and volumetric data rendering.
*   **Agent Telemetry:** A dedicated infrastructure sidebar provides live latency tracking, model usage stats, and status indicators for the entire agentic swarm.
*   **Pinned RAG Chat:** A highly responsive chat interface permanently anchored to the dashboard for seamless interaction with the Research Agent.

### 🛡️ Graceful Degradation (Simulation Mode)
Don't have paid API keys or a massive Docker setup? No problem.
*   **Zero-Setup Execution:** If Postgres, Redis, or Qdrant are unreachable, the backend instantly falls back to in-memory SQLite and local vector caching.
*   **Mock Data Injection:** If external APIs (like Groq, Gemini, or NewsAPI) are missing or rate-limited, HiveMind falls back to sophisticated simulation loops, allowing you to test the complete multi-agent pipeline offline.

---

## 🚀 Getting Started

### Prerequisites
*   Python 3.10+
*   Node.js (for the Next.js frontend)
*   Docker (Optional, for production databases)

### 1. Start the Backend
Navigate to the root directory and run the initialization script. It will boot the Python FastAPI server and attempt to connect to Docker.
```bash
# Windows
.\run_backend.bat
```

### 2. Start the Frontend
Open a second terminal, navigate to the root directory, and launch the Next.js dashboard.
```bash
# Windows
.\run_frontend.bat
```

### 3. Open the Dashboard
Navigate to `http://localhost:3000` in your browser to view the HiveMind terminal.

---

## 🛠️ Technology Stack
*   **Frontend:** Next.js, React, Tailwind CSS, Lucide Icons
*   **Backend:** Python, FastAPI, Loguru
*   **AI/LLMs:** Groq (Llama 3.1), Google Gemini (1.5 Flash/Pro)
*   **Vector Search:** Qdrant (Docker / Local Memory)
*   **Caching & DB:** Redis, PostgreSQL, SQLite
