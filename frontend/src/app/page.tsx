"use client";

import { useEffect, useState } from "react";
import { Navbar } from "@/components/Navbar";
import { HeroSection } from "@/components/HeroSection";
import { PlannerInput } from "@/components/PlannerInput";
import { SupervisorTrace } from "@/components/SupervisorTrace";
import { HitlReviewCard } from "@/components/HitlReviewCard";
import { ItineraryViewer } from "@/components/ItineraryViewer";
import { ToolsModal } from "@/components/ToolsModal";
import { Footer } from "@/components/Footer";
import { api } from "@/lib/api";
import { TravelResponse } from "@/lib/types";
import { AlertCircle, RefreshCw } from "lucide-react";

export default function Home() {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [resultData, setResultData] = useState<TravelResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isToolsOpen, setIsToolsOpen] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("travel_agent_thread_id");
    if (saved) {
      setThreadId(saved);
    }
  }, []);

  const handleGenerateDraft = async (prompt: string) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await api.createTravelPlan(prompt, threadId);
      if (!data.success && data.error) {
        throw new Error(data.error);
      }

      setResultData(data);
      if (data.thread_id) {
        setThreadId(data.thread_id);
        localStorage.setItem("travel_agent_thread_id", data.thread_id);
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("An unexpected error occurred while planning your trip.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleApprovalAction = async (approved: boolean, feedback: string) => {
    if (!threadId) {
      setError("No active trip thread found to approve.");
      return;
    }

    setIsApproving(true);
    setError(null);

    try {
      const data = await api.submitApproval(threadId, approved, feedback);
      if (!data.success && data.error) {
        throw new Error(data.error);
      }

      setResultData(data);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to resume travel plan workflow.");
      }
    } finally {
      setIsApproving(false);
    }
  };

  const handleReset = () => {
    setResultData(null);
    setError(null);
    localStorage.removeItem("travel_agent_thread_id");
    setThreadId(null);
  };

  return (
    <>
      <Navbar onOpenTools={() => setIsToolsOpen(true)} />

      <main className="flex-1 pb-16">
        <HeroSection />

        <PlannerInput
          onSubmit={handleGenerateDraft}
          isLoading={isLoading}
          disabled={resultData?.requires_approval === true}
        />

        {/* Global Error Banner */}
        {error && (
          <div className="w-full max-w-4xl mx-auto px-4 mt-6">
            <div className="flex items-center justify-between p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm shadow-sm">
              <div className="flex items-center space-x-2.5">
                <AlertCircle className="w-5 h-5 shrink-0 text-rose-500" />
                <span>{error}</span>
              </div>
              <button
                onClick={() => setError(null)}
                className="text-xs underline hover:text-rose-900 dark:hover:text-rose-100"
              >
                Dismiss
              </button>
            </div>
          </div>
        )}

        {/* Supervisor Trace Component */}
        {resultData && <SupervisorTrace data={resultData} />}

        {/* Human-in-the-Loop Review Card */}
        {resultData && resultData.requires_approval && (
          <HitlReviewCard
            approvalRequest={resultData.approval_request}
            onApprove={handleApprovalAction}
            isLoading={isApproving}
          />
        )}

        {/* Itinerary Viewer */}
        {resultData && (
          <ItineraryViewer
            data={resultData}
            isDraft={resultData.requires_approval}
            onReset={handleReset}
          />
        )}
      </main>

      <ToolsModal
        isOpen={isToolsOpen}
        onClose={() => setIsToolsOpen(false)}
      />

      <Footer />
    </>
  );
}
