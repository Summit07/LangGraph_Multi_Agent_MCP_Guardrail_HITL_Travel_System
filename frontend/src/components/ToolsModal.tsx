"use client";

import { useState } from "react";
import {
  X,
  Cpu,
  CloudSun,
  MapPin,
  Building,
  Activity,
  Loader2,
  AlertCircle,
  Sparkles,
  ExternalLink,
  Award,
  CheckCircle2,
  BarChart3,
} from "lucide-react";
import { api } from "@/lib/api";
import { BenchmarkRunResponse, EvaluationResponse, ToolsStatusResponse } from "@/lib/types";

interface ToolsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function ToolsModal({ isOpen, onClose }: ToolsModalProps) {
  const [activeTab, setActiveTab] = useState<
    "weather" | "destination" | "hotels" | "status" | "evaluation"
  >("weather");
  const [city, setCity] = useState("Tokyo");
  const [destQuery, setDestQuery] = useState("We want to visit Rome and Florence next spring");
  const [hotelQuery, setHotelQuery] = useState("Best boutique hotels in Shinjuku Tokyo");

  // Evaluation tab state
  const [evalMode, setEvalMode] = useState<"benchmark" | "custom">("benchmark");
  const [benchmarkLimit, setBenchmarkLimit] = useState<number>(1);
  const [customQuery, setCustomQuery] = useState("Plan a 3-day budget trip to Rome under $800");
  const [customPlan, setCustomPlan] = useState(
    "Day 1: Colosseum & Forum ($20 ticket). Stay at YellowSquare Rome hostel ($55/night). Pizza at Pinsere ($12).\n" +
      "Day 2: Vatican Museums ($17) & St. Peter's (Free). Walk Trastevere. Pasta at Da Enzo ($22).\n" +
      "Day 3: Pantheon (Free) & Trevi Fountain. Metro pass ($7/day). Total Estimated Cost: $620."
  );
  const [customContext, setCustomContext] = useState(
    "Colosseum ticket 18 EUR. Roma 72h public transit pass 24 EUR. Flight round-trip JFK to FCO $450. Weather mild 20°C."
  );

  const [loading, setLoading] = useState(false);
  const [output, setOutput] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const runTool = async () => {
    setLoading(true);
    setError(null);
    setOutput(null);

    try {
      if (activeTab === "weather") {
        const res = await api.getWeather(city);
        setOutput(res);
      } else if (activeTab === "destination") {
        const res = await api.extractDestination(destQuery);
        setOutput(res);
      } else if (activeTab === "hotels") {
        const res = await api.searchHotels(hotelQuery);
        setOutput(res);
      } else if (activeTab === "status") {
        const res = await api.getToolsStatus();
        setOutput(res);
      } else if (activeTab === "evaluation") {
        if (evalMode === "benchmark") {
          const res = await api.runBenchmark(benchmarkLimit);
          setOutput(res);
        } else {
          const res = await api.evaluatePlan({
            query: customQuery,
            response: customPlan,
            contexts: [customContext],
          });
          setOutput(res);
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Tool invocation failed");
      }
    } finally {
      setLoading(false);
    }
  };

  const isBenchmarkOutput = (res: unknown): res is BenchmarkRunResponse =>
    Boolean(res && typeof res === "object" && "overall_benchmark_score" in res);

  const isEvaluationOutput = (res: unknown): res is EvaluationResponse =>
    Boolean(res && typeof res === "object" && "overall_score" in res && "metrics" in res);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-3xl rounded-3xl glass-card p-6 shadow-2xl border border-slate-200 dark:border-slate-800 max-h-[92vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-200/80 dark:border-slate-800/80">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                MCP Tools & Ragas Evaluation Explorer
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Directly invoke specialist MCP tools or evaluate pipeline quality with Ragas & LangSmith
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tool Tabs */}
        <div className="flex items-center space-x-1.5 pt-4 pb-2 border-b border-slate-100 dark:border-slate-800 text-xs overflow-x-auto scrollbar-none">
          <button
            onClick={() => {
              setActiveTab("weather");
              setOutput(null);
            }}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-medium transition-all ${
              activeTab === "weather"
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            <CloudSun className="w-3.5 h-3.5" />
            <span>Weather MCP</span>
          </button>

          <button
            onClick={() => {
              setActiveTab("destination");
              setOutput(null);
            }}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-medium transition-all ${
              activeTab === "destination"
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            <MapPin className="w-3.5 h-3.5" />
            <span>Extract Destination</span>
          </button>

          <button
            onClick={() => {
              setActiveTab("hotels");
              setOutput(null);
            }}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-medium transition-all ${
              activeTab === "hotels"
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            <Building className="w-3.5 h-3.5" />
            <span>Tavily Hotels</span>
          </button>

          <button
            onClick={() => {
              setActiveTab("status");
              setOutput(null);
            }}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-medium transition-all ${
              activeTab === "status"
                ? "bg-indigo-600 text-white shadow-sm"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            <span>Server Status</span>
          </button>

          <button
            onClick={() => {
              setActiveTab("evaluation");
              setOutput(null);
            }}
            className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl font-medium transition-all ${
              activeTab === "evaluation"
                ? "bg-purple-600 text-white shadow-sm"
                : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Ragas Evaluation</span>
          </button>
        </div>

        {/* Input / Form area */}
        <div className="py-4 space-y-3">
          {activeTab === "weather" && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                City Name:
              </label>
              <input
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
              />
            </div>
          )}

          {activeTab === "destination" && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Travel Query Prompt:
              </label>
              <input
                type="text"
                value={destQuery}
                onChange={(e) => setDestQuery(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
              />
            </div>
          )}

          {activeTab === "hotels" && (
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Hotel Search Query:
              </label>
              <input
                type="text"
                value={hotelQuery}
                onChange={(e) => setHotelQuery(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
              />
            </div>
          )}

          {activeTab === "status" && (
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Check live connection status and available tools on Tavily, AviationStack, and OpenWeather MCP servers.
            </p>
          )}

          {activeTab === "evaluation" && (
            <div className="space-y-3">
              <div className="flex items-center space-x-3 text-xs">
                <span className="font-semibold text-slate-700 dark:text-slate-300">Mode:</span>
                <label className="flex items-center space-x-1.5 cursor-pointer">
                  <input
                    type="radio"
                    name="evalMode"
                    value="benchmark"
                    checked={evalMode === "benchmark"}
                    onChange={() => setEvalMode("benchmark")}
                    className="accent-purple-600"
                  />
                  <span>System Benchmark</span>
                </label>
                <label className="flex items-center space-x-1.5 cursor-pointer">
                  <input
                    type="radio"
                    name="evalMode"
                    value="custom"
                    checked={evalMode === "custom"}
                    onChange={() => setEvalMode("custom")}
                    className="accent-purple-600"
                  />
                  <span>Custom Query/Plan</span>
                </label>
              </div>

              {evalMode === "benchmark" ? (
                <div className="flex items-center space-x-3 text-xs">
                  <label className="text-slate-600 dark:text-slate-400">Benchmark Cases:</label>
                  <select
                    value={benchmarkLimit}
                    onChange={(e) => setBenchmarkLimit(Number(e.target.value))}
                    className="px-2.5 py-1 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 text-xs focus:outline-none"
                  >
                    <option value={1}>1 Case (Quick Test - Paris 3-Day Budget)</option>
                    <option value={2}>2 Cases (Paris + Tokyo 5-Day Luxury)</option>
                    <option value={3}>3 Cases (Full Suite: Paris, Tokyo, Bali Family)</option>
                  </select>
                </div>
              ) : (
                <div className="space-y-2 text-xs">
                  <div>
                    <label className="block font-medium text-slate-700 dark:text-slate-300 mb-0.5">
                      User Query:
                    </label>
                    <input
                      type="text"
                      value={customQuery}
                      onChange={(e) => setCustomQuery(e.target.value)}
                      className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-slate-700 dark:text-slate-300 mb-0.5">
                      Generated Plan:
                    </label>
                    <textarea
                      rows={3}
                      value={customPlan}
                      onChange={(e) => setCustomPlan(e.target.value)}
                      className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 font-mono text-[11px]"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-slate-700 dark:text-slate-300 mb-0.5">
                      MCP Contexts:
                    </label>
                    <input
                      type="text"
                      value={customContext}
                      onChange={(e) => setCustomContext(e.target.value)}
                      className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 font-mono text-[11px]"
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="flex justify-end pt-1">
            <button
              onClick={runTool}
              disabled={loading}
              className={`inline-flex items-center space-x-1.5 px-4 py-2 rounded-xl text-white text-xs font-medium shadow-sm disabled:opacity-50 transition-all ${
                activeTab === "evaluation"
                  ? "bg-purple-600 hover:bg-purple-500 shadow-purple-500/20"
                  : "bg-indigo-600 hover:bg-indigo-500 shadow-indigo-500/20"
              }`}
            >
              {loading ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : activeTab === "evaluation" ? (
                <Sparkles className="w-3.5 h-3.5" />
              ) : (
                <Activity className="w-3.5 h-3.5" />
              )}
              <span>
                {activeTab === "status"
                  ? "Check Status"
                  : activeTab === "evaluation"
                  ? loading
                    ? "Evaluating via Ragas..."
                    : "Run Ragas Evaluation"
                  : "Invoke MCP Tool"}
              </span>
            </button>
          </div>
        </div>

        {/* Results Area */}
        <div className="flex-1 overflow-y-auto mt-2 p-3.5 rounded-2xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-xs">
          {error && (
            <div className="flex items-center space-x-2 text-rose-500 p-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Ragas Benchmark Report View */}
          {isBenchmarkOutput(output) && (
            <div className="space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
                <div className="flex items-center space-x-2">
                  <Award className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white">
                      Ragas Benchmark Report
                    </h4>
                    <p className="text-[11px] text-slate-500">
                      Evaluated {output.total_cases} test cases • Average Score:{" "}
                      <span className="font-semibold text-purple-600 dark:text-purple-400">
                        {(output.overall_benchmark_score * 100).toFixed(1)}%
                      </span>
                    </p>
                  </div>
                </div>

                <div className="flex items-center space-x-2">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                      output.overall_benchmark_score >= 0.70
                        ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                        : "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                    }`}
                  >
                    {output.overall_benchmark_score >= 0.70 ? "passed" : "needs_review"}
                  </span>

                  {output.langsmith_trace_url && (
                    <a
                      href={output.langsmith_trace_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-xl bg-purple-50 hover:bg-purple-100 dark:bg-purple-950/40 dark:hover:bg-purple-900/60 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800 text-[11px] font-medium transition-colors"
                    >
                      <Activity className="w-3 h-3 animate-pulse text-purple-500" />
                      <span>LangSmith Trace</span>
                      <ExternalLink className="w-3 h-3 opacity-60" />
                    </a>
                  )}
                </div>
              </div>

              {/* Metric Breakdown Bars */}
              <div className="space-y-2">
                <p className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                  SYSTEM-WIDE AVERAGE SCORES:
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {Object.entries(output.average_scores || {}).map(([metric, score]) => (
                    <div
                      key={metric}
                      className="p-2.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800"
                    >
                      <div className="flex justify-between items-center text-[11px] font-medium mb-1">
                        <span className="capitalize">{metric.replace(/_/g, " ")}</span>
                        <span className="font-mono text-purple-600 dark:text-purple-400">
                          {(score * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="w-full bg-slate-100 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                        <div
                          className="bg-purple-600 h-2 rounded-full transition-all duration-500"
                          style={{ width: `${Math.min(100, Math.max(0, score * 100))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Case Results */}
              <div className="space-y-2 pt-2">
                <p className="text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                  EVALUATED BENCHMARK CASES:
                </p>
                {output.case_results.map((c) => (
                  <div
                    key={c.case_id}
                    className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-800 dark:text-slate-200 text-xs">
                        {c.title}
                      </span>
                      <span className="font-mono text-[11px] font-semibold text-purple-600 dark:text-purple-400">
                        Score: {(c.overall_score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 text-[10px]">
                      {Object.entries(c.metrics || {}).map(([mName, mScore]) => (
                        <div
                          key={mName}
                          className="p-1.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-100 dark:border-slate-850"
                        >
                          <div className="text-slate-500 capitalize truncate">
                            {mName.replace(/_/g, " ")}
                          </div>
                          <div className="font-bold text-slate-700 dark:text-slate-300">
                            {(mScore * 100).toFixed(0)}%
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Ragas Single Evaluation View */}
          {isEvaluationOutput(output) && (
            <div className="space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
                <div className="flex items-center space-x-2">
                  <Award className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white">
                      Ragas Evaluation Score
                    </h4>
                    <p className="text-[11px] text-slate-500">
                      Composite Score:{" "}
                      <span className="font-semibold text-purple-600 dark:text-purple-400">
                        {(output.overall_score * 100).toFixed(1)}%
                      </span>
                    </p>
                  </div>
                </div>

                <div className="flex items-center space-x-2">
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                      output.overall_score >= 0.70
                        ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                        : "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                    }`}
                  >
                    {output.overall_score >= 0.70 ? "passed" : "needs_review"}
                  </span>

                  {output.langsmith_trace_url && (
                    <a
                      href={output.langsmith_trace_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-xl bg-purple-50 hover:bg-purple-100 dark:bg-purple-950/40 dark:hover:bg-purple-900/60 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800 text-[11px] font-medium transition-colors"
                    >
                      <Activity className="w-3 h-3 animate-pulse text-purple-500" />
                      <span>LangSmith Trace</span>
                      <ExternalLink className="w-3 h-3 opacity-60" />
                    </a>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                {output.metrics.map((m) => (
                  <div
                    key={m.name}
                    className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 space-y-1.5"
                  >
                    <div className="flex justify-between items-center text-xs font-semibold">
                      <span className="capitalize">{m.name.replace(/_/g, " ")}</span>
                      <span className="font-mono text-purple-600 dark:text-purple-400">
                        {(m.score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="w-full bg-slate-100 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                      <div
                        className="bg-purple-600 h-2 rounded-full transition-all duration-500"
                        style={{ width: `${Math.min(100, Math.max(0, m.score * 100))}%` }}
                      />
                    </div>
                    {m.reason && (
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed pt-1">
                        {m.reason}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Standard JSON Fallback (for MCP tool calls) */}
          {output && !isBenchmarkOutput(output) && !isEvaluationOutput(output) && (
            <pre className="font-mono text-slate-800 dark:text-slate-200 whitespace-pre-wrap break-words">
              {JSON.stringify(output, null, 2)}
            </pre>
          )}

          {!output && !error && !loading && (
            <p className="text-slate-400 text-center py-6 font-sans">
              Select an option above and click the action button to inspect real-time responses.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
