import {
  ShieldCheck,
  ShieldAlert,
  Plane,
  Building,
  CloudSun,
  Wallet,
  CalendarDays,
  Bot,
  Hash,
  Activity,
  ExternalLink,
} from "lucide-react";
import { TravelResponse } from "@/lib/types";

interface SupervisorTraceProps {
  data: TravelResponse;
}

const AGENT_META: Record<
  string,
  { label: string; icon: React.ReactNode; color: string; border: string }
> = {
  flight_agent: {
    label: "Flight Agent",
    icon: <Plane className="w-3.5 h-3.5" />,
    color: "bg-sky-500/10 text-sky-600 dark:text-sky-400",
    border: "border-sky-200 dark:border-sky-800",
  },
  hotel_agent: {
    label: "Hotel Agent",
    icon: <Building className="w-3.5 h-3.5" />,
    color: "bg-amber-500/10 text-amber-600 dark:text-amber-400",
    border: "border-amber-200 dark:border-amber-800",
  },
  weather_agent: {
    label: "Weather Agent",
    icon: <CloudSun className="w-3.5 h-3.5" />,
    color: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
    border: "border-emerald-200 dark:border-emerald-800",
  },
  budget_agent: {
    label: "Budget Agent",
    icon: <Wallet className="w-3.5 h-3.5" />,
    color: "bg-violet-500/10 text-violet-600 dark:text-violet-400",
    border: "border-violet-200 dark:border-violet-800",
  },
  itinerary_agent: {
    label: "Itinerary Agent",
    icon: <CalendarDays className="w-3.5 h-3.5" />,
    color: "bg-fuchsia-500/10 text-fuchsia-600 dark:text-fuchsia-400",
    border: "border-fuchsia-200 dark:border-fuchsia-800",
  },
};

export function SupervisorTrace({ data }: SupervisorTraceProps) {
  const guardrailAllowed = data.guardrail_allowed !== false;
  const constraints = data.trip_constraints || {};
  const selectedAgents = data.selected_agents || [];

  return (
    <div className="w-full max-w-4xl mx-auto px-4 mt-6">
      <div className="glass-card rounded-3xl p-5 sm:p-6 shadow-lg border border-slate-200/90 dark:border-slate-800/90 relative overflow-hidden transition-all">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 border border-indigo-200 dark:border-indigo-800">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center space-x-2">
                <span>Supervisor Agent Routing</span>
                {data.llm_calls ? (
                  <span className="text-[11px] font-normal text-slate-400 dark:text-slate-500 flex items-center space-x-0.5">
                    <Hash className="w-3 h-3" />
                    <span>{data.llm_calls} LLM calls</span>
                  </span>
                ) : null}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Dynamic orchestration plan
              </p>
            </div>
          </div>

          {/* Right badges: LangSmith Trace & Guardrail pill */}
          <div className="flex items-center flex-wrap gap-2">
            {data.trace_url && (
              <a
                href={data.trace_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/40 dark:hover:bg-indigo-900/60 dark:text-indigo-300 dark:border-indigo-800 transition-colors shadow-sm"
                title="Inspect execution trace in LangSmith"
              >
                <Activity className="w-3.5 h-3.5 text-indigo-500 animate-pulse" />
                <span>LangSmith Trace</span>
                <ExternalLink className="w-3 h-3 opacity-60" />
              </a>
            )}

            {guardrailAllowed ? (
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
                <span>Guardrail Passed</span>
              </span>
            ) : (
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-medium bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800">
                <ShieldAlert className="w-3.5 h-3.5 text-rose-500" />
                <span>Guardrail Blocked</span>
              </span>
            )}
          </div>
        </div>

        {/* Supervisor reasoning */}
        {data.supervisor_reasoning && (
          <div className="my-3.5 p-3 rounded-2xl bg-slate-50/80 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800/60 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
            <span className="font-semibold text-indigo-600 dark:text-indigo-400">
              Reasoning:{" "}
            </span>
            {data.supervisor_reasoning}
          </div>
        )}

        {/* Selected Agents Chips */}
        {selectedAgents.length > 0 && (
          <div className="mt-3">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400 block mb-2">
              Assigned Specialist Agents:
            </span>
            <div className="flex flex-wrap gap-2">
              {selectedAgents.map((agentName) => {
                const meta = AGENT_META[agentName] || {
                  label: agentName,
                  icon: <Bot className="w-3.5 h-3.5" />,
                  color: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
                  border: "border-slate-200 dark:border-slate-700",
                };

                return (
                  <div
                    key={agentName}
                    className={`inline-flex items-center space-x-1.5 px-3 py-1 rounded-xl text-xs font-medium border ${meta.color} ${meta.border} shadow-sm`}
                  >
                    {meta.icon}
                    <span>{meta.label}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Extracted Constraints */}
        {(constraints.destination || constraints.duration || constraints.budget) && (
          <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800/80 flex flex-wrap gap-2 text-xs">
            {constraints.destination && (
              <span className="px-2.5 py-0.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-100 dark:border-indigo-900">
                📍 {constraints.destination}
              </span>
            )}
            {constraints.duration && (
              <span className="px-2.5 py-0.5 rounded-lg bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border border-purple-100 dark:border-purple-900">
                ⏱️ {constraints.duration}
              </span>
            )}
            {constraints.budget && (
              <span className="px-2.5 py-0.5 rounded-lg bg-pink-50 dark:bg-pink-950/40 text-pink-700 dark:text-pink-300 border border-pink-100 dark:border-pink-900">
                💵 {constraints.budget}
              </span>
            )}
            {constraints.travel_style && (
              <span className="px-2.5 py-0.5 rounded-lg bg-sky-50 dark:bg-sky-950/40 text-sky-700 dark:text-sky-300 border border-sky-100 dark:border-sky-900">
                🎒 {constraints.travel_style}
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
