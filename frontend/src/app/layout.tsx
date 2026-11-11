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
      <head>
        {/* Suppress unhandled rejections and warnings from third-party browser extensions (e.g. MetaMask inpage.js) */}
        <script
          dangerouslySetInnerHTML={{
            __html: `
              (function() {
                if (typeof window === 'undefined') return;
                function isExtensionNoise(msg, stack, file) {
                  var str = ((msg || '') + ' ' + (stack || '') + ' ' + (file || '')).toLowerCase();
                  return str.indexOf('metamask') !== -1 ||
                         str.indexOf('failed to connect to metamask') !== -1 ||
                         str.indexOf('error restoring session') !== -1 ||
                         str.indexOf('nkbihfbeogaeaoehlefnkodbefgpgknn') !== -1;
                }

                window.addEventListener('unhandledrejection', function(event) {
                  var reason = event.reason;
                  var msg = reason ? (reason.message || String(reason)) : '';
                  var stack = reason ? (reason.stack || '') : '';
                  if (isExtensionNoise(msg, stack, '')) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                  }
                }, true);

                window.addEventListener('error', function(event) {
                  var msg = event.message || '';
                  var file = event.filename || '';
                  var stack = event.error ? (event.error.stack || '') : '';
                  if (isExtensionNoise(msg, stack, file)) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                  }
                }, true);

                var origWarn = console.warn;
                console.warn = function() {
                  var joined = Array.prototype.slice.call(arguments).map(function(arg) {
                    return arg ? (arg.message || arg.stack || String(arg)) : '';
                  }).join(' ');
                  if (isExtensionNoise(joined, '', '')) return;
                  return origWarn.apply(console, arguments);
                };

                var origError = console.error;
                console.error = function() {
                  var joined = Array.prototype.slice.call(arguments).map(function(arg) {
                    return arg ? (arg.message || arg.stack || String(arg)) : '';
                  }).join(' ');
                  if (isExtensionNoise(joined, '', '')) return;
                  return origError.apply(console, arguments);
                };
              })();
            `,
          }}
        />
      </head>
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
