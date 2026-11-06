"use client";

import { useState } from "react";
import { Send, Loader2, Sparkles, CornerDownLeft } from "lucide-react";

interface PlannerInputProps {
  onSubmit: (prompt: string) => void;
  isLoading: boolean;
  disabled?: boolean;
}

const QUICK_PROMPTS = [
  {
    label: "🇯🇵 7-Day Japan Trip",
    prompt:
      "Plan a complete 7 days Japan trip from Bangladesh including flights, hotels and sightseeing under 2 lakhs.",
  },
  {
    label: "🇦🇪 5-Day Dubai Luxury & Budget",
    prompt:
      "Plan a 5 days Dubai trip from Dhaka with flights, hotels and sightseeing recommendations.",
  },
  {
    label: "🇹🇭 7-Day Thailand Explorer",
    prompt:
      "Plan a 7 days Thailand trip from Bangladesh with budget hotels, beaches, and sightseeing.",
  },
  {
    label: "🇪🇺 10-Day Europe Scenic",
    prompt:
      "Plan a 10 days Switzerland and Italy trip including trains, scenic spots, and budget advice.",
  },
];

export function PlannerInput({ onSubmit, isLoading, disabled }: PlannerInputProps) {
  const [input, setInput] = useState("");

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim() || isLoading || disabled) return;
    onSubmit(input.trim());
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleQuickPrompt = (prompt: string) => {
    setInput(prompt);
  };

  return (
    <div className="w-full max-w-4xl mx-auto px-4">
      <div className="glass-card rounded-3xl p-4 sm:p-6 shadow-xl border border-slate-200/90 dark:border-slate-800/90 relative overflow-hidden transition-all duration-300 hover:shadow-2xl hover:border-indigo-500/30">
        {/* Subtle accent gradient border on top */}
        <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500" />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="relative">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Where would you like to travel? e.g. Plan a 7-day trip to Tokyo and Kyoto for two people with flights, mid-range boutique hotels, and cultural landmarks under $3,000..."
              rows={3}
              disabled={isLoading || disabled}
              className="w-full resize-none rounded-2xl bg-slate-50/80 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 px-4 py-3.5 text-sm sm:text-base text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/60 focus:border-transparent transition-all"
            />
          </div>

          {/* Quick Prompts Bar & Submit Button */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-1">
            <div className="flex items-center space-x-1.5 overflow-x-auto pb-1 sm:pb-0 scrollbar-none text-xs">
              <span className="text-slate-400 dark:text-slate-500 font-medium whitespace-nowrap pl-0.5">
                Examples:
              </span>
              {QUICK_PROMPTS.map((item, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleQuickPrompt(item.prompt)}
                  disabled={isLoading || disabled}
                  className="whitespace-nowrap px-2.5 py-1 rounded-xl bg-slate-100 hover:bg-indigo-50 dark:bg-slate-800 dark:hover:bg-indigo-950/60 text-slate-700 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-300 border border-slate-200/80 dark:border-slate-700/80 transition-colors"
                >
                  {item.label}
                </button>
              ))}
            </div>

            <div className="flex items-center justify-between sm:justify-end space-x-3 shrink-0">
              <span className="text-[11px] text-slate-400 dark:text-slate-500 hidden md:flex items-center space-x-1">
                <span>Press</span>
                <kbd className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-[10px] font-mono">
                  Ctrl
                </kbd>
                <span>+</span>
                <kbd className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-[10px] font-mono">
                  Enter
                </kbd>
              </span>

              <button
                type="submit"
                disabled={isLoading || !input.trim() || disabled}
                className="inline-flex items-center justify-center space-x-2 px-5 py-2.5 rounded-2xl bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-500 hover:via-purple-500 hover:to-pink-500 text-white font-medium text-sm shadow-md shadow-indigo-500/25 disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-lg hover:shadow-indigo-500/30 active:scale-[0.98] transition-all"
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Planning Trip...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    <span>Generate Draft Plan</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
