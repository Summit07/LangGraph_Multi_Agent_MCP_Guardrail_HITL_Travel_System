import { ShieldCheck, UserCheck, Sparkles, Network, ArrowRight } from "lucide-react";

export function HeroSection() {
  return (
    <section className="text-center py-8 sm:py-12 max-w-4xl mx-auto px-4">
      {/* Top pill badge */}
      <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-pink-500/10 border border-indigo-200/60 dark:border-indigo-800/60 text-indigo-700 dark:text-indigo-300 mb-6 shadow-sm backdrop-blur-md">
        <Sparkles className="w-3.5 h-3.5 text-indigo-500 animate-pulse" />
        <span>Next.js 16 + FastAPI + LangGraph Orchestration</span>
      </div>

      {/* Main Title */}
      <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white leading-[1.15] mb-5">
        Plan Your Dream Trip With{" "}
        <span className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-500 dark:from-indigo-400 dark:via-purple-300 dark:to-pink-400 bg-clip-text text-transparent">
          Intelligent AI Agents
        </span>
      </h1>

      {/* Subtitle */}
      <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto mb-8 font-normal leading-relaxed">
        Autonomous specialist agents search flights via AviationStack, discover hotels via Tavily,
        track live weather via OpenWeather, and optimize your budget — while keeping you in control with
        Human-in-the-Loop approval.
      </p>

      {/* Architecture Highlights Pills */}
      <div className="flex flex-wrap items-center justify-center gap-2 sm:gap-3 text-xs">
        <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-card text-slate-700 dark:text-slate-300">
          <Network className="w-3.5 h-3.5 text-indigo-500" />
          <span className="font-medium">Supervisor Routing</span>
        </div>
        <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-card text-slate-700 dark:text-slate-300">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
          <span className="font-medium">Input Guardrails</span>
        </div>
        <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-card text-slate-700 dark:text-slate-300">
          <UserCheck className="w-3.5 h-3.5 text-purple-500" />
          <span className="font-medium">Human-in-the-Loop Review</span>
        </div>
        <div className="flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-card text-slate-700 dark:text-slate-300">
          <span className="w-2 h-2 rounded-full bg-cyan-400" />
          <span className="font-medium">Live MCP Tools</span>
        </div>
      </div>
    </section>
  );
}
