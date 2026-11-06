"use client";

import { useState } from "react";
import {
  X,
  Cpu,
  CloudSun,
  MapPin,
  Building,
  Plane,
  Activity,
  Loader2,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import { ToolsStatusResponse } from "@/lib/types";

interface ToolsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function ToolsModal({ isOpen, onClose }: ToolsModalProps) {
  const [activeTab, setActiveTab] = useState<"weather" | "destination" | "hotels" | "status">("weather");
  const [city, setCity] = useState("Tokyo");
  const [destQuery, setDestQuery] = useState("We want to visit Rome and Florence next spring");
  const [hotelQuery, setHotelQuery] = useState("Best boutique hotels in Shinjuku Tokyo");
  const [loading, setLoading] = useState(false);
  const [output, setOutput] = useState<unknown>(null);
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

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-2xl rounded-3xl glass-card p-6 shadow-2xl border border-slate-200 dark:border-slate-800 max-h-[90vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-200/80 dark:border-slate-800/80">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                MCP Tools Explorer
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Test FastAPI MCP endpoints directly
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

          <div className="flex justify-end">
            <button
              onClick={runTool}
              disabled={loading}
              className="inline-flex items-center space-x-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium shadow-sm disabled:opacity-50 transition-all"
            >
              {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Activity className="w-3.5 h-3.5" />}
              <span>{activeTab === "status" ? "Check Status" : "Invoke MCP Tool"}</span>
            </button>
          </div>
        </div>

        {/* Results Area */}
        <div className="flex-1 overflow-y-auto mt-2 p-3 rounded-2xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 font-mono text-xs">
          {error && (
            <div className="flex items-center space-x-2 text-rose-500 p-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {output ? (
            <pre className="text-slate-800 dark:text-slate-200 whitespace-pre-wrap break-words">
              {JSON.stringify(output, null, 2)}
            </pre>
          ) : !error && !loading ? (
            <p className="text-slate-400 text-center py-6 font-sans">
              Click &quot;Invoke MCP Tool&quot; to inspect real-time responses.
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
