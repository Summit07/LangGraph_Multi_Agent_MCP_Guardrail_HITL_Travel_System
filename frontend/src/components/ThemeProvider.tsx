"use client";

import * as React from "react";
import { ThemeProvider as NextThemesProvider } from "next-themes";

export function ThemeProvider({
  children,
  ...props
}: React.ComponentProps<typeof NextThemesProvider>) {
  React.useEffect(() => {
    const isExtensionNoise = (msg = "", stack = "", file = "") => {
      const str = `${msg} ${stack} ${file}`.toLowerCase();
      return (
        str.includes("metamask") ||
        str.includes("failed to connect to metamask") ||
        str.includes("error restoring session") ||
        str.includes("nkbihfbeogaeaoehlefnkodbefgpgknn")
      );
    };

    const handleUnhandledRejection = (event: PromiseRejectionEvent) => {
      const reason = event.reason;
      const msg = reason?.message || String(reason || "");
      const stack = reason?.stack || "";
      if (isExtensionNoise(msg, stack)) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    };

    const handleError = (event: ErrorEvent) => {
      const msg = event.message || "";
      const file = event.filename || "";
      const stack = event.error?.stack || "";
      if (isExtensionNoise(msg, stack, file)) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    };

    window.addEventListener("unhandledrejection", handleUnhandledRejection, true);
    window.addEventListener("error", handleError, true);

    const originalWarn = console.warn;
    console.warn = (...args: unknown[]) => {
      const joined = args
        .map((arg) => (arg instanceof Error ? `${arg.message} ${arg.stack}` : String(arg)))
        .join(" ");
      if (isExtensionNoise(joined)) return;
      originalWarn.apply(console, args);
    };

    const originalError = console.error;
    console.error = (...args: unknown[]) => {
      const joined = args
        .map((arg) => (arg instanceof Error ? `${arg.message} ${arg.stack}` : String(arg)))
        .join(" ");
      if (isExtensionNoise(joined)) return;
      originalError.apply(console, args);
    };

    return () => {
      window.removeEventListener("unhandledrejection", handleUnhandledRejection, true);
      window.removeEventListener("error", handleError, true);
      console.warn = originalWarn;
      console.error = originalError;
    };
  }, []);

  return <NextThemesProvider {...props}>{children}</NextThemesProvider>;
}
