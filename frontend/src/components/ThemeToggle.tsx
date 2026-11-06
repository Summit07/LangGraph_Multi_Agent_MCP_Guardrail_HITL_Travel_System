"use client";

import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Moon, Sun, Monitor } from "lucide-react";

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <div className="w-9 h-9 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-900/50" />
    );
  }

  const cycleTheme = () => {
    if (theme === "dark") setTheme("light");
    else if (theme === "light") setTheme("system");
    else setTheme("dark");
  };

  return (
    <button
      onClick={cycleTheme}
      className="relative p-2 rounded-xl glass-panel hover:border-indigo-400 dark:hover:border-indigo-500 transition-all duration-300 text-slate-700 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
      title={`Current: ${theme || "system"}. Click to switch theme`}
      aria-label="Toggle theme"
    >
      {theme === "dark" ? (
        <Moon className="w-5 h-5 text-indigo-400 animate-in fade-in zoom-in-75 duration-300" />
      ) : theme === "light" ? (
        <Sun className="w-5 h-5 text-amber-500 animate-in fade-in zoom-in-75 duration-300" />
      ) : (
        <Monitor className="w-5 h-5 text-slate-500 animate-in fade-in zoom-in-75 duration-300" />
      )}
    </button>
  );
}
