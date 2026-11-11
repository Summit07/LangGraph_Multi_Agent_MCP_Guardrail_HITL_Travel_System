"use client";

import { useEffect, useState } from "react";
import { Compass, Cpu, ExternalLink, Activity, LogOut, User } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import { api } from "@/lib/api";
import { AuthUser } from "@/lib/types";

interface NavbarProps {
  onOpenTools: () => void;
  user?: AuthUser | null;
  onLogout?: () => void;
}

export function Navbar({ onOpenTools, user, onLogout }: NavbarProps) {
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let isMounted = true;
    const checkStatus = async () => {
      try {
        await api.getHealth();
        if (isMounted) setBackendOnline(true);
      } catch {
        if (isMounted) setBackendOnline(false);
      }
    };

    checkStatus();
    const interval = setInterval(checkStatus, 30000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <header className="sticky top-0 z-40 w-full glass-panel border-b border-slate-200/80 dark:border-slate-800/80 shadow-sm backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center space-x-3">
          <div className="relative p-2.5 rounded-2xl bg-gradient-to-tr from-indigo-600 via-violet-600 to-pink-500 shadow-md shadow-indigo-500/25">
            <Compass className="w-5 h-5 text-white animate-spin-slow" />
            <div className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-emerald-400 rounded-full border-2 border-white dark:border-slate-900" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-xl font-bold tracking-tight bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 dark:from-indigo-400 dark:via-purple-300 dark:to-pink-400 bg-clip-text text-transparent">
                Travel Agent AI
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950/80 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                v2.0
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">
              LangGraph • MCP • Supervisor • HITL
            </p>
          </div>
        </div>

        {/* Right side controls */}
        <div className="flex items-center space-x-2 sm:space-x-3">
          {/* Backend Status Pill */}
          <div
            className={`flex items-center space-x-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
              backendOnline === true
                ? "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800/60"
                : backendOnline === false
                ? "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800/60"
                : "bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700"
            }`}
            title={
              backendOnline === true
                ? "FastAPI Backend is connected on port 8000"
                : backendOnline === false
                ? "FastAPI Backend unreachable. Please start backend on port 8000"
                : "Checking backend connectivity..."
            }
          >
            <span
              className={`w-2 h-2 rounded-full ${
                backendOnline === true
                  ? "bg-emerald-500 animate-pulse"
                  : backendOnline === false
                  ? "bg-rose-500"
                  : "bg-amber-400"
              }`}
            />
            <span className="hidden md:inline">
              {backendOnline === true
                ? "FastAPI Live"
                : backendOnline === false
                ? "FastAPI Offline"
                : "Connecting..."}
            </span>
          </div>

          {/* MCP Tools Explorer Trigger (only shown after login) */}
          {user && (
            <button
              onClick={onOpenTools}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-panel text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-indigo-400 dark:hover:border-indigo-500 transition-all hover:bg-indigo-50/50 dark:hover:bg-indigo-950/30"
            >
              <Cpu className="w-3.5 h-3.5 text-indigo-500" />
              <span className="hidden sm:inline">MCP Tools</span>
            </button>
          )}

          {/* Swagger Documentation Link */}
          <a
            href={`${process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-panel text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-indigo-400 dark:hover:border-indigo-500 transition-all hover:bg-indigo-50/50 dark:hover:bg-indigo-950/30"
            title="Open interactive Swagger OpenAPI Docs"
          >
            <Activity className="w-3.5 h-3.5 text-purple-500" />
            <span className="hidden sm:inline">Swagger API</span>
            <ExternalLink className="w-3 h-3 opacity-60" />
          </a>

          {/* Signed-in user pill & Logout */}
          {user && (
            <div className="flex items-center space-x-1.5">
              <div
                className="hidden lg:flex items-center space-x-1.5 px-2.5 py-1.5 rounded-xl bg-indigo-50/80 dark:bg-indigo-950/50 border border-indigo-200/80 dark:border-indigo-800/80 text-xs font-medium text-indigo-700 dark:text-indigo-300"
                title={user.email}
              >
                <User className="w-3.5 h-3.5 text-indigo-500" />
                <span className="max-w-[110px] truncate">{user.name}</span>
              </div>

              <button
                onClick={onLogout}
                className="flex items-center space-x-1 px-2.5 py-1.5 rounded-xl glass-panel text-xs font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/40 hover:border-rose-300 dark:hover:border-rose-800 transition-all"
                title="Sign out"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          )}

          {/* Dark / Light Mode Switch */}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
