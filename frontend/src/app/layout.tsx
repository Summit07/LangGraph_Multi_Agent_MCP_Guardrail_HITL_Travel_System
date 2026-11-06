import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/ThemeProvider";

export const metadata: Metadata = {
  title: "Travel Agent AI | Multi-Agent Travel Planner",
  description:
    "AI Travel Planner powered by LangGraph, MCP, Supervisor Agent, Input Guardrails, and Human-in-the-Loop approval.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen relative font-sans antialiased selection:bg-indigo-500 selection:text-white">
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange={false}
        >
          {/* Ambient Glowing Aurora Background Orbs */}
          <div className="fixed inset-0 pointer-events-none -z-10 overflow-hidden">
            <div className="absolute -top-40 -left-40 w-96 h-96 bg-gradient-to-tr from-violet-600/25 via-indigo-500/20 to-transparent rounded-full blur-3xl animate-pulse-slow" />
            <div className="absolute top-1/4 -right-40 w-[30rem] h-[30rem] bg-gradient-to-bl from-pink-500/20 via-purple-600/15 to-transparent rounded-full blur-3xl animate-float" />
            <div className="absolute -bottom-40 left-1/3 w-[36rem] h-[36rem] bg-gradient-to-tr from-cyan-500/20 via-sky-600/15 to-transparent rounded-full blur-3xl animate-pulse-slow" />
            <div className="absolute inset-0 bg-mesh-light dark:bg-mesh-dark opacity-60" />
          </div>

          <div className="relative z-0 min-h-screen flex flex-col">
            {children}
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}
