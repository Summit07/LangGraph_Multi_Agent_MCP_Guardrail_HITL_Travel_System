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
} from "lucide-react";
import { TravelResponse } from "@/lib/types";

interface ItineraryViewerProps {
  data: TravelResponse;
  isDraft: boolean;
  onReset: () => void;
}

export function ItineraryViewer({ data, isDraft, onReset }: ItineraryViewerProps) {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<"itinerary" | "specialists">("itinerary");

  const markdownContent = data.answer || data.itinerary || "";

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
              onClick={onReset}
              className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs font-medium text-slate-700 dark:text-slate-300 transition-colors"
            >
              <span>New Plan</span>
            </button>
          </div>
        </div>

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
