"use client";

import React, { useState, useEffect } from "react";
import { Search, ChevronRight, Activity, Zap, ShieldAlert, Cpu } from "lucide-react";
import ReactMarkdown from 'react-markdown';

export default function Page() {
  const [activeTicker, setActiveTicker] = useState("NVDA");
  const [quote, setQuote] = useState<any>(null);
  const [anomaly, setAnomaly] = useState<any>(null);
  const [debate, setDebate] = useState<any>(null);
  const [agentStatus, setAgentStatus] = useState<any>(null);
  const [loadingDebate, setLoadingDebate] = useState(false);
  const [chatInput, setChatInput] = useState("");
  const [chatResponse, setChatResponse] = useState<string | null>(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [searchInput, setSearchInput] = useState("");
  const [watchList, setWatchList] = useState(["NVDA", "TSLA", "AAPL", "MSFT", "AMZN"]);

  // Fetch real-time data when ticker changes
  useEffect(() => {
    fetchQuote(activeTicker);
    fetchAnomaly(activeTicker);
    fetchLatestAlert(activeTicker);
  }, [activeTicker]);

  // Periodic status check
  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 10000);
    return () => clearInterval(interval);
  }, []);

  const fetchQuote = async (ticker: string) => {
    try {
      const res = await fetch(`/api/market/quote/${ticker}?period=5d`);
      if (res.ok) setQuote(await res.json());
    } catch (err) { console.error("Quote fetch error", err); }
  };

  const fetchAnomaly = async (ticker: string) => {
    try {
      const res = await fetch(`/api/market/anomaly/${ticker}`);
      if (res.ok) setAnomaly(await res.json());
    } catch (err) { console.error("Anomaly fetch error", err); }
  };

  const fetchLatestAlert = async (ticker: string) => {
    try {
      const res = await fetch(`/api/alerts/?ticker=${ticker}&limit=1`);
      if (res.ok) {
        const data = await res.json();
        setDebate(data.alerts && data.alerts.length > 0 ? data.alerts[0] : null);
      }
    } catch (err) { console.error("Alert fetch error", err); }
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(`/api/agents/status`);
      if (res.ok) setAgentStatus(await res.json());
    } catch (err) { console.error("Status fetch error", err); }
  };

  const triggerPipeline = async () => {
    setLoadingDebate(true);
    setDebate(null); // Clear current to show loading state
    try {
      const res = await fetch(`/api/agents/debate/trigger`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker: activeTicker }),
      });
      if (res.ok) {
        const data = await res.json();
        // Standardize output to match alert format
        setDebate({
          trigger_type: "manual_trigger",
          priority: data.verdict?.recommended_action || "watch",
          news_summary: data.news,
          bull_thesis: data.bull,
          bear_thesis: data.bear,
          verdict: data.verdict,
        });
      }
    } catch (err) { console.error("Debate trigger error", err); }
    finally { setLoadingDebate(false); }
  };

  const handleChat = async (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && chatInput.trim()) {
      e.preventDefault();
      setChatLoading(true);
      setChatResponse(null);
      try {
        const res = await fetch(`/api/agents/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker: activeTicker, query: chatInput }),
        });
        if (res.ok) {
          const data = await res.json();
          setChatResponse(data.response);
        }
      } catch (err) { console.error("Chat error", err); }
      finally { 
        setChatLoading(false);
        setChatInput("");
      }
    }
  };

  // Helper formatting functions
  const formatMoney = (val: number) => val ? `$${val.toFixed(2)}` : "---";
  const formatPct = (val: number) => {
    if (val === undefined || val === null) return "---";
    return val > 0 ? `+${val.toFixed(2)}%` : `${val.toFixed(2)}%`;
  };

  return (
    <div className="flex flex-col h-screen w-full text-slate-300 font-body">
      {/* ────────────────────────────────────────────────────────────────────────
          TOPBAR 
      ──────────────────────────────────────────────────────────────────────── */}
      <header className="h-16 shrink-0 w-full flex items-center justify-between px-8 glass-panel border-b border-white/5 z-20 relative">
        <div className="flex items-center gap-8">
          <div className="flex items-center font-display font-semibold text-white tracking-[0.2em] text-sm uppercase">
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-cyan-500 to-blue-500 flex items-center justify-center mr-4 shadow-[0_0_15px_rgba(6,182,212,0.5)]">
              <Zap className="w-4 h-4 text-white" />
            </div>
            Hive-Mind
          </div>
        </div>

        <div className="flex items-center gap-4 glass-panel-elevated px-4 py-2 rounded-full border-white/10 shadow-lg">
          <div className="flex items-center gap-2 text-emerald-400 font-data text-[11px] uppercase tracking-widest font-bold">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse-glow shadow-[0_0_8px_#10B981]"></div>
            Live Session
          </div>
        </div>
      </header>

      {/* ────────────────────────────────────────────────────────────────────────
          MAIN LAYOUT BODY
      ──────────────────────────────────────────────────────────────────────── */}
      <div className="flex flex-1 min-h-0 overflow-hidden relative">
        
        {/* SIDEBAR */}
        <aside className="w-[280px] shrink-0 flex flex-col glass-panel border-r border-white/5 z-10 shadow-2xl backdrop-blur-xl">
          <div className="p-6 border-b border-white/5">
            <div className="relative flex items-center group">
              <Search className="absolute left-4 w-4 h-4 text-slate-500 group-focus-within:text-cyan-400 transition-colors" />
              <input 
                type="text" 
                placeholder="Search ticker (e.g. GOOG)..." 
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value.toUpperCase())}
                autoComplete="off"
                onKeyDown={(e) => {
                  if (e.key === "Enter" && searchInput.trim()) {
                    const newTicker = searchInput.trim();
                    if (!watchList.includes(newTicker)) {
                      setWatchList([newTicker, ...watchList]);
                    }
                    setActiveTicker(newTicker);
                    setSearchInput("");
                  }
                }}
                className="w-full !bg-transparent hover:!bg-white/5 !text-slate-100 font-body text-[14px] pl-11 pr-4 py-3 rounded-xl outline-none border border-white/10 focus:border-cyan-400/50 focus:shadow-[0_0_15px_rgba(6,182,212,0.2)] transition-all placeholder:text-slate-500"
              />
            </div>
          </div>
          
          <div className="flex-1 overflow-y-auto px-4 py-4 space-y-2">
            {watchList.map((ticker) => (
              <div key={ticker} onClick={() => setActiveTicker(ticker)}
                className={`p-4 cursor-pointer transition-all duration-300 rounded-xl relative overflow-hidden group ${ticker === activeTicker ? "bg-white/10 border border-white/10 shadow-lg" : "hover:bg-white/5 border border-transparent"}`}
              >
                {ticker === activeTicker && <div className="absolute left-0 top-0 bottom-0 w-[4px] bg-cyan-400 shadow-[0_0_12px_rgba(6,182,212,0.6)]"></div>}
                <div className="flex justify-between items-center pl-2">
                  <span className={`font-display text-[16px] font-semibold tracking-wide ${ticker === activeTicker ? "text-white" : "text-slate-300"}`}>{ticker}</span>
                  <ChevronRight className={`w-4 h-4 transition-transform duration-300 ${ticker === activeTicker ? "text-cyan-400 translate-x-1" : "text-slate-600 opacity-0 group-hover:opacity-100 group-hover:translate-x-0 -translate-x-2"}`} />
                </div>
              </div>
            ))}
          </div>
        </aside>

        {/* ────────────────────────────────────────────────────────────────────────
            CENTER CONTENT
        ──────────────────────────────────────────────────────────────────────── */}
        <main className="flex-1 flex flex-col min-w-0 relative">
          
          {/* PRICE STRIP */}
          <div className="h-[100px] shrink-0 flex items-center justify-between px-10 bg-slate-900/40 backdrop-blur-md border-b border-white/5 z-10 shadow-sm relative overflow-x-auto overflow-y-hidden">
            <div className="flex items-baseline gap-6 shrink-0 mr-8">
              <span className="font-display text-4xl font-bold text-white tracking-tight drop-shadow-md">{activeTicker}</span>
              <span className="font-data text-[44px] font-light text-slate-100 tracking-tighter leading-none">
                {quote ? formatMoney(quote.price) : "---"}
              </span>
              <span className={`font-data text-[20px] font-medium ml-2 px-3 py-1 rounded-md backdrop-blur-sm flex items-center ${quote?.change_pct >= 0 ? "text-emerald-400 bg-emerald-400/10 border border-emerald-400/20" : "text-rose-400 bg-rose-400/10 border border-rose-400/20"}`}>
                <span className="mr-1.5 text-sm">{quote?.change_pct >= 0 ? "▲" : "▼"}</span> {formatPct(quote?.change_pct)}
              </span>
            </div>
            
            <div className="flex items-center gap-8 shrink-0">
              <div className="flex flex-col gap-1.5 w-24">
                <span className="font-display text-[10px] text-slate-500 uppercase tracking-[0.15em] font-semibold whitespace-nowrap">Volume 24h</span>
                <span className="font-data text-[16px] text-slate-200">
                  {quote?.volume ? (quote.volume / 1000000).toFixed(1) + "M" : "---"}
                </span>
              </div>
              <div className="w-[1px] h-10 bg-white/10 shrink-0 mx-2"></div>
              <div className="flex flex-col gap-1.5 w-32">
                <span className="font-display text-[10px] text-slate-500 uppercase tracking-[0.15em] font-semibold whitespace-nowrap">Price Z-Score</span>
                <span className={`font-data text-[16px] font-bold ${anomaly?.price?.is_anomaly ? "text-rose-400" : "text-slate-200"}`}>
                  {anomaly?.price?.z_score?.toFixed(2) || "---"}
                </span>
              </div>
              <div className="w-[1px] h-10 bg-white/10 shrink-0 mx-2"></div>
              <button 
                onClick={triggerPipeline}
                disabled={loadingDebate}
                className="group relative flex items-center gap-2 bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 text-white shadow-[0_0_20px_rgba(6,182,212,0.3)] hover:shadow-[0_0_30px_rgba(6,182,212,0.5)] px-6 py-3 rounded-xl font-display text-[12px] uppercase tracking-widest font-bold transition-all disabled:opacity-50 overflow-hidden shrink-0 ml-4"
              >
                <div className="absolute inset-0 bg-white/20 translate-y-full group-hover:translate-y-0 transition-transform duration-300"></div>
                {loadingDebate ? <Activity className="w-4 h-4 animate-spin relative z-10" /> : <Zap className="w-4 h-4 relative z-10" />}
                <span className="relative z-10 whitespace-nowrap">{loadingDebate ? "Agents Running..." : "Trigger Agents"}</span>
              </button>
            </div>
          </div>

          {/* SCROLLABLE DASHBOARD AREA */}
          <div className="flex-1 flex flex-col min-h-0 p-6 gap-6 relative">
            
            {/* Split layout for insights and debate - internally scrollable */}
            <div className="flex-1 grid grid-cols-1 xl:grid-cols-2 gap-6 min-h-0 h-full">
              
              {/* LEFT: INSIGHT FEED */}
              <div className="flex flex-col h-full animate-slideIn min-h-0" style={{animationDelay: "0.1s"}}>
                <div className="font-display text-[11px] text-slate-400 font-bold tracking-[0.2em] uppercase mb-4 flex items-center shrink-0">
                  <Cpu className="w-4 h-4 mr-2 text-slate-500" />
                  News Intelligence
                </div>

                <div className={`flex-1 glass-panel rounded-2xl p-6 flex flex-col relative overflow-y-auto transition-all duration-500 ${debate ? 'border-t-[4px] border-t-rose-500 shadow-[0_-10px_30px_rgba(244,63,94,0.1)]' : ''}`}>
                  {!debate && !loadingDebate && (
                    <div className="flex flex-col items-center justify-center h-full text-slate-500 font-body text-[15px] opacity-70">
                      <ShieldAlert className="w-12 h-12 mb-4 text-slate-600 stroke-1" />
                      No active alerts. Click "Trigger Agents" to run pipeline.
                    </div>
                  )}
                  {loadingDebate && (
                    <div className="flex flex-col items-center justify-center h-full gap-5 text-cyan-400">
                      <div className="relative">
                        <div className="absolute inset-0 bg-cyan-400/20 rounded-full blur-xl animate-pulse-glow"></div>
                        <Activity className="w-10 h-10 relative z-10" />
                      </div>
                      <span className="font-display text-[12px] tracking-[0.2em] uppercase animate-pulse">Parsing Global Feeds...</span>
                    </div>
                  )}
                  {debate && !loadingDebate && (
                    <div className="animate-slideIn">
                      <div className="flex items-center gap-3 mb-6 font-display text-[11px] text-slate-400 uppercase tracking-widest font-bold flex-wrap">
                        <span className="text-rose-400 bg-rose-500/10 border border-rose-500/20 px-3 py-1 rounded-md shadow-sm">
                          {debate.priority?.toUpperCase() || "HIGH"} PRIORITY
                        </span>
                        <span className="opacity-50">·</span>
                        <span className="text-white font-data">{activeTicker}</span>
                        <span className="opacity-50">·</span>
                        <span className="text-slate-400 break-words">{debate.news_summary?.event_type || "ANOMALY"}</span>
                      </div>
                      
                      <div className="font-body text-[15px] text-slate-200 leading-relaxed font-light prose prose-invert max-w-none">
                        <ReactMarkdown>{debate.news_summary?.summary || "No summary provided by News Agent."}</ReactMarkdown>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* RIGHT: DEBATE WINDOW */}
              <div className="flex flex-col h-full animate-slideIn min-h-0" style={{animationDelay: "0.2s"}}>
                <div className="font-display text-[11px] text-slate-400 font-bold tracking-[0.2em] uppercase mb-4 flex items-center shrink-0">
                  <Activity className="w-4 h-4 mr-2 text-slate-500" />
                  Agent Consensus
                </div>

                <div className="flex-1 rounded-2xl flex flex-col glass-panel overflow-hidden">
                  <div className="px-6 py-4 border-b border-white/5 bg-white/5 font-display text-[11px] text-slate-400 uppercase tracking-[0.15em] flex justify-between items-center backdrop-blur-md shrink-0">
                    <span>Multi-Agent Debate Pipeline</span>
                    <span className="text-cyan-400">{activeTicker}</span>
                  </div>
                  
                  {!debate && !loadingDebate ? (
                     <div className="flex-1 flex items-center justify-center text-slate-500 font-body text-[15px] opacity-70">Awaiting market signal...</div>
                  ) : loadingDebate ? (
                    <div className="flex-1 flex flex-col items-center justify-center gap-5 text-violet-400">
                      <div className="relative">
                        <div className="absolute inset-0 bg-violet-400/20 rounded-full blur-xl animate-pulse-glow"></div>
                        <Activity className="w-10 h-10 relative z-10" />
                      </div>
                      <span className="font-display text-[12px] tracking-[0.2em] uppercase animate-pulse">Synthesizing Arguments...</span>
                    </div>
                  ) : (
                    <div className="flex flex-col h-full overflow-y-auto">
                      <div className="grid grid-cols-1 md:grid-cols-2">
                        {/* Bull */}
                        <div className="p-6 border-r border-white/5 border-b border-b-white/5 md:border-b-0 flex flex-col relative bg-gradient-to-b from-emerald-500/5 to-transparent">
                          <div className="font-display text-[12px] font-bold tracking-[0.15em] mb-2 text-emerald-400 flex items-center">
                            <div className="w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#10B981] mr-3 shrink-0"></div> BULL CASE
                          </div>
                          <div className="font-display text-[10px] text-slate-500 mb-4 uppercase tracking-widest">Confidence: <span className="text-emerald-400">{debate.bull_thesis?.confidence_score}%</span></div>
                          <div className="font-body text-[14px] text-slate-200 leading-relaxed mb-4 font-light prose prose-invert prose-sm">
                            <ReactMarkdown>{debate.bull_thesis?.thesis || ""}</ReactMarkdown>
                          </div>
                          {debate.bull_thesis?.evidence && (
                            <div className="mt-auto font-body text-[12px] text-slate-400 space-y-2">
                              {debate.bull_thesis.evidence.slice(0, 2).map((ev: string, i: number) => (
                                <div key={i} className="flex items-start bg-emerald-400/5 p-2 rounded-lg border border-emerald-400/10">
                                  <span className="text-emerald-500 mr-2 font-bold mt-0.5">→</span> <span className="leading-relaxed"><ReactMarkdown>{ev}</ReactMarkdown></span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                        
                        {/* Bear */}
                        <div className="p-6 flex flex-col relative bg-gradient-to-b from-rose-500/5 to-transparent">
                          <div className="font-display text-[12px] font-bold tracking-[0.15em] mb-2 text-rose-400 flex items-center">
                            <div className="w-2 h-2 rounded-full bg-rose-400 shadow-[0_0_8px_#F43F5E] mr-3 shrink-0"></div> BEAR CASE
                          </div>
                          <div className="font-display text-[10px] text-slate-500 mb-4 uppercase tracking-widest">Confidence: <span className="text-rose-400">{debate.bear_thesis?.confidence_score}%</span></div>
                          <div className="font-body text-[14px] text-slate-200 leading-relaxed mb-4 font-light prose prose-invert prose-sm">
                            <ReactMarkdown>{debate.bear_thesis?.thesis || ""}</ReactMarkdown>
                          </div>
                          {debate.bear_thesis?.evidence && (
                            <div className="mt-auto font-body text-[12px] text-slate-400 space-y-2">
                              {debate.bear_thesis.evidence.slice(0, 2).map((ev: string, i: number) => (
                                <div key={i} className="flex items-start bg-rose-400/5 p-2 rounded-lg border border-rose-400/10">
                                  <span className="text-rose-500 mr-2 font-bold mt-0.5">→</span> <span className="leading-relaxed"><ReactMarkdown>{ev}</ReactMarkdown></span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>

                      {/* JUDGE */}
                      <div className="p-6 border-t border-white/5 bg-slate-900/50 relative backdrop-blur-xl mt-auto">
                        <div className="absolute top-0 left-0 w-full h-1 bg-violet-500/10">
                          <div className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 shadow-[0_0_15px_#8B5CF6]" style={{ width: `${debate.verdict?.confidence || 0}%` }}></div>
                        </div>
                        
                        <div className="flex justify-between items-center mb-4 mt-2">
                          <div className="font-display text-[12px] font-bold tracking-[0.2em] text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-fuchsia-400 flex items-center">
                            <span className="text-violet-400 mr-3 text-lg">⚖</span> VERDICT
                          </div>
                          <div className="font-display text-[10px] font-bold tracking-[0.15em] px-3 py-1.5 rounded-md text-amber-400 border border-amber-400/30 bg-amber-400/10 shadow-[0_0_15px_rgba(245,158,11,0.15)] uppercase">
                            ACTION: {debate.verdict?.recommended_action || "UNKNOWN"}
                          </div>
                        </div>
                        
                        <div className="font-body text-[14px] text-white/90 italic leading-relaxed mb-4 pl-4 border-l-4 border-violet-500/50 bg-violet-500/5 py-3 pr-4 rounded-r-lg">
                          "{debate.verdict?.reasoning}"
                        </div>
                        <div className="font-display text-[10px] text-amber-400 flex items-center bg-amber-400/10 border border-amber-400/20 inline-flex px-3 py-1.5 rounded-md">
                          <span className="font-bold mr-3 uppercase tracking-[0.15em] opacity-80">Uncertainty:</span> {debate.verdict?.uncertainty}
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>


            
          </div>
        </main>

        {/* ────────────────────────────────────────────────────────────────────────
            RIGHT SIDEBAR - Agent Activity & Research Chat
        ──────────────────────────────────────────────────────────────────────── */}
        <aside className="w-[380px] shrink-0 flex flex-col glass-panel border-l border-white/5 shadow-[-20px_0_40px_rgba(0,0,0,0.2)] relative z-20 backdrop-blur-2xl">
          
          <div className="p-6 pb-4 border-b border-white/5 bg-white/[0.02]">
            <div className="font-display text-[11px] font-bold text-slate-400 tracking-[0.2em] uppercase flex items-center">
              <Cpu className="w-4 h-4 mr-3 text-slate-500" />
              Agent Infrastructure
            </div>
          </div>

          <div className="flex-1 overflow-y-auto">
            {(() => {
              const agentMetadata: Record<string, { model: string, type: string, latency: string }> = {
                "Market Monitor": { model: "Z-Score Engine", type: "Statistical Anomaly", latency: "< 5ms" },
                "News Intelligence": { model: "Llama 3.1 8B", type: "RAG Ingestor", latency: "~1.2s" },
                "Sentiment Agent": { model: "FinBERT Simulation", type: "NLP Momentum", latency: "~220ms" },
                "Bull Agent": { model: "Gemini 1.5 Flash", type: "Adversarial Bull", latency: "~1.8s" },
                "Bear Agent": { model: "Gemini 1.5 Flash", type: "Adversarial Bear", latency: "~1.9s" },
                "Judge Agent": { model: "Gemini 1.5 Pro", type: "Synthesis & Verdict", latency: "~2.4s" },
                "Research Agent": { model: "Gemini RAG", type: "Conversational Q&A", latency: "~1.5s" },
              };

              return agentStatus?.agents?.map((agent: any, i: number) => {
                const meta = agentMetadata[agent.name] || { model: "System Node", type: "Background Service", latency: "N/A" };
                return (
                  <div key={i} className="flex flex-col border-b border-white/5 p-4 px-6 hover:bg-white/5 transition-all group cursor-default">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-2 h-2 rounded-full shrink-0 ${agent.status === 'ready' ? 'bg-emerald-400 shadow-[0_0_10px_#10B981]' : 'bg-rose-500 shadow-[0_0_10px_#F43F5E]'}`}
                        ></div>
                        <div className="font-display text-[12px] font-semibold tracking-wide text-slate-200">
                          {agent.name}
                        </div>
                      </div>
                      <div className="font-data text-[10px] text-emerald-400 uppercase tracking-[0.2em] font-bold bg-emerald-400/10 px-2 py-0.5 rounded">
                        {agent.status}
                      </div>
                    </div>
                    <div className="pl-5 flex flex-col gap-1.5 font-display text-[10px] text-slate-500 uppercase tracking-wider font-medium">
                      <div className="flex justify-between items-center">
                        <span>Engine</span>
                        <span className="text-slate-300 lowercase font-data text-[11px]">{meta.model}</span>
                      </div>
                      <div className="flex justify-between items-center">
                        <span>Role</span>
                        <span className="text-slate-300 lowercase font-data text-[11px]">{meta.type}</span>
                      </div>
                      <div className="flex justify-between items-center mt-1 pt-1 border-t border-white/5">
                        <span>Latency</span>
                        <span className="text-cyan-400 font-data text-[11px]">{meta.latency}</span>
                      </div>
                    </div>
                  </div>
                );
              }) || <div className="p-6 text-slate-500 font-display text-[11px] tracking-widest uppercase">Connecting to Core...</div>;
            })()}

            <div className="p-6 pt-8 pb-4 border-b border-white/5 bg-white/[0.02] border-t mt-4">
              <div className="font-display text-[11px] font-bold text-slate-400 tracking-[0.2em] uppercase flex items-center">
                <Activity className="w-4 h-4 mr-3 text-slate-500" />
                Storage Backend
              </div>
            </div>
            <div className="p-4 px-6 border-b border-white/5 flex justify-between items-center hover:bg-white/5 transition-colors">
              <span className="text-slate-300 font-display text-[11px] tracking-wide uppercase">Vector Store</span>
              <span className="text-cyan-400 font-data text-[12px] bg-cyan-400/10 px-2 py-1 rounded-md">{agentStatus?.storage?.vectors || "---"}</span>
            </div>
            <div className="p-4 px-6 border-b border-white/5 flex justify-between items-center hover:bg-white/5 transition-colors">
              <span className="text-slate-300 font-display text-[11px] tracking-wide uppercase">Memory Cache</span>
              <span className="text-cyan-400 font-data text-[12px] bg-cyan-400/10 px-2 py-1 rounded-md">{agentStatus?.storage?.cache || "---"}</span>
            </div>
            <div className="p-4 px-6 border-b border-white/5 flex justify-between items-center hover:bg-white/5 transition-colors pb-8">
              <span className="text-slate-300 font-display text-[11px] tracking-wide uppercase">Primary LLM</span>
              <span className="text-cyan-400 font-data text-[12px] bg-cyan-400/10 px-2 py-1 rounded-md">{agentStatus?.llm?.groq || "---"}</span>
            </div>
          </div>

          {/* BOTTOM: RESEARCH CHAT MOVED TO SIDEBAR */}
          <div className="shrink-0 p-5 border-t border-white/5 bg-slate-900/60 backdrop-blur-md flex flex-col gap-4 relative z-30">
            {chatResponse && (
              <div className="glass-panel-elevated rounded-xl flex flex-col font-body text-[13px] text-slate-100 leading-relaxed shadow-lg border-l-[3px] border-l-cyan-400 max-h-[50vh]">
                <div className="p-4 pb-2 border-b border-white/5 font-display text-[10px] text-cyan-400 tracking-[0.2em] uppercase font-bold flex items-center shrink-0">
                  <Zap className="w-3 h-3 mr-2" /> Research Synthesis
                </div>
                <div className="p-4 overflow-y-auto prose prose-invert prose-sm">
                  <ReactMarkdown>{chatResponse}</ReactMarkdown>
                </div>
              </div>
            )}
            
            <div className="glass-panel-elevated rounded-xl flex items-center px-4 py-3 shadow-lg focus-within:border-cyan-400/50 focus-within:bg-white/10 transition-all duration-300 relative overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/5 to-transparent opacity-0 group-focus-within:opacity-100 transition-opacity"></div>
              <span className="font-display text-[10px] mr-3 text-cyan-400 font-bold tracking-[0.15em] uppercase relative z-10 flex items-center shrink-0">
                {chatLoading ? "Thinking" : "Query"} <ChevronRight className="ml-1 w-3 h-3 text-cyan-400/50"/>
              </span>
              <input 
                type="text" 
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={handleChat}
                disabled={chatLoading}
                autoComplete="off"
                placeholder={`Ask about ${activeTicker}...`}
                style={{ color: "#ffffff", backgroundColor: "transparent" }}
                className="flex-1 border-none outline-none font-body text-[13px] caret-cyan-400 w-full placeholder:text-slate-500 font-light relative z-10 disabled:opacity-50"
              />
            </div>
          </div>
        </aside>

      </div>
    </div>
  );
}
