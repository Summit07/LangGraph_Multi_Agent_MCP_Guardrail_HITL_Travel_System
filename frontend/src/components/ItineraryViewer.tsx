"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Copy,
  Check,
  Printer,
  Sparkles,
  Plane,
  Building,
  CloudSun,
  Wallet,
  Calendar,
  Layers,
  Loader2,
  Activity,
  ExternalLink,
  AlertCircle,
  Award,
} from "lucide-react";
import { api } from "@/lib/api";
import { EvaluationResponse, TravelResponse } from "@/lib/types";

interface ItineraryViewerProps {
  data: TravelResponse;
  isDraft: boolean;
  onReset: () => void;
}

export function ItineraryViewer({ data, isDraft, onReset }: ItineraryViewerProps) {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<"itinerary" | "specialists">("itinerary");
  const [evaluating, setEvaluating] = useState(false);
  const [evalResult, setEvalResult] = useState<EvaluationResponse | null>(null);
  const [evalError, setEvalError] = useState<string | null>(null);

  const markdownContent = data.answer || data.itinerary || "";

  const handleEvaluate = async () => {
    setEvaluating(true);
    setEvalError(null);
    try {
      const destination = data.trip_constraints?.destination || "Destination";
      const duration = data.trip_constraints?.duration || "a trip";
      const budget = data.trip_constraints?.budget || "";
      const userQuery = `Plan ${duration} to ${destination}${budget ? ` under ${budget}` : ""}`;

      const res = await api.evaluatePlan({
        thread_id: data.thread_id || undefined,
        query: userQuery,
        response: markdownContent,
        contexts: [
          data.flight_results || "AviationStack flights verified",
          data.hotel_results || "Tavily hotel accommodations verified",
          data.weather_results || "OpenWeather forecasts verified",
          data.budget_results || "Budget breakdown verified",
        ].filter(Boolean),
      });
      setEvalResult(res);
    } catch (err: unknown) {
      setEvalError(err instanceof Error ? err.message : "Ragas evaluation failed");
    } finally {
      setEvaluating(false);
    }
  };

  const handleCopy = () => {
    if (!markdownContent) return;
    navigator.clipboard.writeText(markdownContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="w-full max-w-4xl mx-auto px-4 mt-6 animate-in fade-in duration-500">
      <div className="glass-card rounded-3xl p-6 sm:p-8 shadow-2xl border border-slate-200/90 dark:border-slate-800/90 relative overflow-hidden">
        {/* Top Header */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-5 border-b border-slate-200/80 dark:border-slate-800/80">
          <div>
            <div className="flex items-center space-x-2">
              <span
                className={`text-[11px] font-semibold uppercase tracking-wider px-2.5 py-0.5 rounded-full ${
                  isDraft
                    ? "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300 dark:border-amber-800"
                    : "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800"
                }`}
              >
                {isDraft ? "Draft Plan" : "Final Polished Plan"}
              </span>
              <span className="text-xs text-slate-400 font-mono">
                Thread: {data.thread_id?.slice(0, 14)}...
              </span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-white mt-1">
              {isDraft ? "AI Draft Travel Itinerary" : "Your Finalized AI Travel Plan"}
            </h2>
          </div>

          {/* Action buttons */}
          <div className="flex items-center space-x-2 self-end sm:self-auto">
            <button
              onClick={handleCopy}
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-medium text-slate-700 dark:text-slate-300 hover:border-indigo-400 dark:hover:border-indigo-500 hover:text-indigo-600 dark:hover:text-indigo-400 transition-all shadow-sm"
              title="Copy markdown to clipboard"
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-500" />
                  <span className="text-emerald-600 dark:text-emerald-400">Copied!</span>
                </>
              ) : (
                <>
                  <Copy className="w-3.5 h-3.5" />
                  <span>Copy</span>
                </>
              )}
            </button>

            <button
              onClick={handlePrint}
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-medium text-slate-700 dark:text-slate-300 hover:border-indigo-400 dark:hover:border-indigo-500 hover:text-indigo-600 dark:hover:text-indigo-400 transition-all shadow-sm"
              title="Print or export as PDF"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>Print</span>
            </button>

            <button
              onClick={handleEvaluate}
              disabled={evaluating}
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-purple-200 dark:border-purple-800 bg-purple-50 hover:bg-purple-100 dark:bg-purple-950/40 dark:hover:bg-purple-900/60 text-xs font-medium text-purple-700 dark:text-purple-300 transition-all shadow-sm disabled:opacity-50"
              title="Evaluate this itinerary with Ragas metrics and trace in LangSmith"
            >
              {evaluating ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Sparkles className="w-3.5 h-3.5 text-purple-500" />
              )}
              <span>{evaluating ? "Evaluating..." : "Ragas Score"}</span>
            </button>

            <button
              onClick={onReset}
              className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs font-medium text-slate-700 dark:text-slate-300 transition-colors"
            >
              <span>New Plan</span>
            </button>
          </div>
        </div>

        {/* Inline Ragas Evaluation Card */}
        {evalError && (
          <div className="my-4 p-3 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-xs flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 text-rose-500 shrink-0" />
              <span>{evalError}</span>
            </div>
            <button
              onClick={() => setEvalError(null)}
              className="text-xs underline hover:text-rose-900 dark:hover:text-rose-100"
            >
              Dismiss
            </button>
          </div>
        )}

        {evalResult && (
          <div className="my-4 p-4 rounded-2xl bg-purple-50/60 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-800/80 animate-in fade-in duration-300">
            <div className="flex items-center justify-between pb-3 border-b border-purple-200/60 dark:border-purple-800/60">
              <div className="flex items-center space-x-2.5">
                <div className="p-1.5 rounded-xl bg-purple-100 dark:bg-purple-900/60 text-purple-700 dark:text-purple-300">
                  <Award className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-bold text-slate-900 dark:text-white flex items-center space-x-2">
                    <span>Ragas Pipeline Quality Score:</span>
                    <span className="text-purple-600 dark:text-purple-400 font-extrabold text-sm">
                      {(evalResult.overall_score * 100).toFixed(1)}%
                    </span>
                  </h4>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">
                    Faithfulness to MCP context, user constraint adherence, feasibility & agent goal
                  </p>
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                    evalResult.overall_score >= 0.70
                      ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                      : "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
                  }`}
                >
                  {evalResult.overall_score >= 0.70 ? "passed" : "needs_review"}
                </span>

                {evalResult.langsmith_trace_url && (
                  <a
                    href={evalResult.langsmith_trace_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-xl bg-purple-100/80 hover:bg-purple-200 dark:bg-purple-900/40 dark:hover:bg-purple-900/70 text-purple-800 dark:text-purple-200 text-[11px] font-medium transition-colors"
                  >
                    <Activity className="w-3 h-3 text-purple-500 animate-pulse" />
                    <span>LangSmith Trace</span>
                    <ExternalLink className="w-3 h-3 opacity-60" />
                  </a>
                )}

                <button
                  onClick={() => setEvalResult(null)}
                  className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-xs"
                  title="Close evaluation card"
                >
                  ✕
                </button>
              </div>
            </div>

            {/* Metrics breakdown grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-3">
              {evalResult.metrics.map((m) => (
                <div
                  key={m.name}
                  className="p-2.5 rounded-xl bg-white dark:bg-slate-900/80 border border-purple-100 dark:border-purple-900/50 shadow-xs"
                >
                  <div className="flex justify-between items-center text-[10px] text-slate-500 dark:text-slate-400 mb-1">
                    <span className="capitalize truncate">{m.name.replace(/_/g, " ")}</span>
                    <span className="font-mono font-bold text-purple-600 dark:text-purple-400">
                      {(m.score * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="w-full bg-slate-100 dark:bg-slate-800 h-1.5 rounded-full overflow-hidden">
                    <div
                      className="bg-purple-600 h-1.5 rounded-full transition-all duration-500"
                      style={{ width: `${Math.min(100, Math.max(0, m.score * 100))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* View Tabs */}
        <div className="flex items-center space-x-2 my-4 border-b border-slate-100 dark:border-slate-800 pb-2">
          <button
            onClick={() => setActiveTab("itinerary")}
            className={`inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
              activeTab === "itinerary"
                ? "bg-indigo-600 text-white shadow-md shadow-indigo-500/20"
                : "text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-100 dark:hover:bg-slate-800/60"
            }`}
          >
            <Calendar className="w-3.5 h-3.5" />
            <span>Integrated Itinerary</span>
          </button>

          {(data.flight_results ||
            data.hotel_results ||
            data.weather_results ||
            data.budget_results) && (
            <button
              onClick={() => setActiveTab("specialists")}
              className={`inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                activeTab === "specialists"
                  ? "bg-indigo-600 text-white shadow-md shadow-indigo-500/20"
                  : "text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-100 dark:hover:bg-slate-800/60"
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>Specialist Agent Data</span>
            </button>
          )}
        </div>

        {/* Tab Content */}
        {activeTab === "itinerary" ? (
          <div className="prose-itinerary max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {markdownContent}
            </ReactMarkdown>
          </div>
        ) : (
          <div className="space-y-4 text-xs">
            {data.flight_results && (
              <div className="p-4 rounded-2xl bg-sky-50/50 dark:bg-sky-950/20 border border-sky-100 dark:border-sky-900/50">
                <div className="flex items-center space-x-2 font-semibold text-sky-700 dark:text-sky-300 mb-2">
                  <Plane className="w-4 h-4" />
                  <span>Flight Specialist Intelligence (AviationStack)</span>
                </div>
                <div className="text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                  {data.flight_results}
                </div>
              </div>
            )}

            {data.hotel_results && (
              <div className="p-4 rounded-2xl bg-amber-50/50 dark:bg-amber-950/20 border border-amber-100 dark:border-amber-900/50">
                <div className="flex items-center space-x-2 font-semibold text-amber-700 dark:text-amber-300 mb-2">
                  <Building className="w-4 h-4" />
                  <span>Hotel Specialist Intelligence (Tavily Search)</span>
                </div>
                <div className="text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                  {data.hotel_results}
                </div>
              </div>
            )}

            {data.weather_results && (
              <div className="p-4 rounded-2xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900/50">
                <div className="flex items-center space-x-2 font-semibold text-emerald-700 dark:text-emerald-300 mb-2">
                  <CloudSun className="w-4 h-4" />
                  <span>Weather Specialist Intelligence (OpenWeather MCP)</span>
                </div>
                <div className="text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                  {data.weather_results}
                </div>
              </div>
            )}

            {data.budget_results && (
              <div className="p-4 rounded-2xl bg-violet-50/50 dark:bg-violet-950/20 border border-violet-100 dark:border-violet-900/50">
                <div className="flex items-center space-x-2 font-semibold text-violet-700 dark:text-violet-300 mb-2">
                  <Wallet className="w-4 h-4" />
                  <span>Budget Analyst Intelligence</span>
                </div>
                <div className="text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                  {data.budget_results}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
