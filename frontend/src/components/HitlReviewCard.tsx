"use client";

import { useState } from "react";
import { UserCheck, CheckCircle2, RotateCcw, AlertCircle, Loader2 } from "lucide-react";
import confetti from "canvas-confetti";

interface HitlReviewCardProps {
  approvalRequest?: string;
  onApprove: (approved: boolean, feedback: string) => Promise<void>;
  isLoading: boolean;
}

export function HitlReviewCard({
  approvalRequest,
  onApprove,
  isLoading,
}: HitlReviewCardProps) {
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleAction = async (approved: boolean) => {
    setError(null);
    if (!approved && !feedback.trim()) {
      setError("Please provide revision feedback before requesting changes.");
      return;
    }

    if (approved) {
      try {
        confetti({
          particleCount: 80,
          spread: 60,
          origin: { y: 0.7 },
        });
      } catch {
        // Confetti fallback
      }
    }

    try {
      await onApprove(approved, feedback.trim());
      setFeedback("");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to submit approval.");
      }
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto px-4 mt-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="relative rounded-3xl p-6 sm:p-7 glass-card border-2 border-amber-400/80 dark:border-amber-500/70 shadow-2xl overflow-hidden">
        {/* Glowing aura badge on background */}
        <div className="absolute -top-16 -right-16 w-44 h-44 bg-gradient-to-br from-amber-400/20 to-orange-500/10 rounded-full blur-2xl pointer-events-none" />

        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-5 border-b border-amber-200/60 dark:border-amber-800/40">
          <div className="flex items-center space-x-3">
            <div className="relative p-2.5 rounded-2xl bg-gradient-to-tr from-amber-500 to-orange-500 text-white shadow-md shadow-amber-500/20">
              <UserCheck className="w-5 h-5" />
              <span className="absolute -top-1 -right-1 flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-amber-500"></span>
              </span>
            </div>
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-400">
                Human-in-the-Loop Review
              </span>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                Review the Draft Itinerary
              </h3>
            </div>
          </div>

          <span className="text-xs px-3 py-1 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-300 dark:border-amber-800 font-medium">
            Waiting for Your Decision
          </span>
        </div>

        <p className="mt-4 text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
          {approvalRequest ||
            "Please review the generated draft travel plan below. Approve it to polish into a complete final itinerary, or provide revision feedback to adjust hotels, flights, or activities."}
        </p>

        {error && (
          <div className="mt-3.5 flex items-center space-x-2 text-xs text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/40 p-2.5 rounded-xl border border-rose-200 dark:border-rose-800">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="mt-4">
          <textarea
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            disabled={isLoading}
            placeholder="Optional revision notes, e.g. 'Can we switch the Day 2 hotel to a beachfront resort and reduce the flight budget by 20%'..."
            rows={2}
            className="w-full resize-none rounded-2xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 px-4 py-2.5 text-xs sm:text-sm text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500/50"
          />
        </div>

        <div className="mt-4 flex flex-col sm:flex-row items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => handleAction(false)}
            disabled={isLoading}
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-5 py-2.5 rounded-2xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium text-xs sm:text-sm transition-all"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RotateCcw className="w-4 h-4 text-amber-500" />
            )}
            <span>Revise Draft</span>
          </button>

          <button
            type="button"
            onClick={() => handleAction(true)}
            disabled={isLoading}
            className="w-full sm:w-auto inline-flex items-center justify-center space-x-2 px-6 py-2.5 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-medium text-xs sm:text-sm shadow-md shadow-emerald-500/20 active:scale-[0.98] transition-all"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <CheckCircle2 className="w-4 h-4" />
            )}
            <span>Approve & Generate Final</span>
          </button>
        </div>
      </div>
    </div>
  );
}
