"use client";

import { useEffect, useState } from "react";
import { Navbar } from "@/components/Navbar";
import { AuthGate } from "@/components/AuthGate";
import { HeroSection } from "@/components/HeroSection";
import { PlannerInput } from "@/components/PlannerInput";
import { SupervisorTrace } from "@/components/SupervisorTrace";
import { HitlReviewCard } from "@/components/HitlReviewCard";
import { ItineraryViewer } from "@/components/ItineraryViewer";
import { ToolsModal } from "@/components/ToolsModal";
import { Footer } from "@/components/Footer";
import {
  api,
  clearAuthSession,
  getStoredUser,
  setUnauthorizedHandler,
} from "@/lib/api";
import { AuthUser, TravelResponse } from "@/lib/types";
import { AlertCircle, Loader2 } from "lucide-react";

const getThreadStorageKey = (userId: string) => `travel_agent_thread_id_${userId}`;

export default function Home() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [sessionNotice, setSessionNotice] = useState<string | null>(null);

  const [threadId, setThreadId] = useState<string | null>(null);
  const [resultData, setResultData] = useState<TravelResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isToolsOpen, setIsToolsOpen] = useState(false);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
      setResultData(null);
      setThreadId(null);
      setError(null);
      setIsToolsOpen(false);
      setSessionNotice("Your session expired or is invalid. Please sign in again.");
    });

    const storedUser = getStoredUser();
    if (storedUser) {
      setUser(storedUser);
      const savedThread = localStorage.getItem(getThreadStorageKey(storedUser.id));
      if (savedThread) {
        setThreadId(savedThread);
      }
    }
    setAuthChecked(true);

    return () => {
      setUnauthorizedHandler(null);
    };
  }, []);

  const handleAuthenticated = (authenticatedUser: AuthUser) => {
    setUser(authenticatedUser);
    setSessionNotice(null);
    setError(null);
    const savedThread = localStorage.getItem(getThreadStorageKey(authenticatedUser.id));
    setThreadId(savedThread || null);
  };

  const handleLogout = () => {
    clearAuthSession();
    setUser(null);
    setResultData(null);
    setThreadId(null);
    setError(null);
    setIsToolsOpen(false);
    setSessionNotice(null);
  };

  const handleGenerateDraft = async (prompt: string) => {
    if (!user) return;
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
        localStorage.setItem(getThreadStorageKey(user.id), data.thread_id);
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
    if (!user) return;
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
    if (user) {
      localStorage.removeItem(getThreadStorageKey(user.id));
    }
    setThreadId(null);
  };

  return (
    <>
      <Navbar
        onOpenTools={() => setIsToolsOpen(true)}
        user={user}
        onLogout={handleLogout}
      />

      <main className="flex-1 pb-16">
        {!authChecked ? (
          <div className="flex items-center justify-center py-28 text-slate-500 dark:text-slate-400">
            <Loader2 className="w-6 h-6 animate-spin mr-2 text-indigo-500" />
            <span className="text-sm font-medium">Checking session...</span>
          </div>
        ) : !user ? (
          <AuthGate
            onAuthenticated={handleAuthenticated}
            sessionNotice={sessionNotice}
          />
        ) : (
          <>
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
          </>
        )}
      </main>

      {user && (
        <ToolsModal
          isOpen={isToolsOpen}
          onClose={() => setIsToolsOpen(false)}
        />
      )}

      <Footer />
    </>
  );
}
