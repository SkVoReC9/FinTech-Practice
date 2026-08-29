const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8080";

export type LogLevel = "INFO" | "WARN" | "ERROR";

type LogContext = Record<string, string | number | boolean | null | undefined>;

function toConsole(level: LogLevel, message: string, context?: LogContext): void {
  const payload = context ? { message, ...context } : message;
  if (level === "ERROR") {
    console.error("[fintech]", payload);
  } else if (level === "WARN") {
    console.warn("[fintech]", payload);
  } else {
    console.info("[fintech]", payload);
  }
}

async function shipToApi(
  level: LogLevel,
  message: string,
  context?: LogContext,
): Promise<void> {
  try {
    const clean: Record<string, string | number | boolean | null> = {};
    if (context) {
      for (const [key, value] of Object.entries(context)) {
        if (value !== undefined) clean[key] = value;
      }
    }
    await fetch(`${API_BASE}/client-logs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        level,
        message,
        context: Object.keys(clean).length ? clean : undefined,
      }),
      keepalive: true,
    });
  } catch {
    // Never break UI because remote log shipping failed.
  }
}

export function log(
  level: LogLevel,
  message: string,
  context?: LogContext,
): void {
  toConsole(level, message, context);
  void shipToApi(level, message, context);
}

export const logger = {
  info: (message: string, context?: LogContext) => log("INFO", message, context),
  warn: (message: string, context?: LogContext) => log("WARN", message, context),
  error: (message: string, context?: LogContext) => log("ERROR", message, context),
};

export function installGlobalErrorHandlers(): void {
  window.addEventListener("error", (event) => {
    logger.error("window_error", {
      message: event.message,
      source: event.filename,
      line: event.lineno,
    });
  });
  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    const message =
      reason instanceof Error
        ? reason.message
        : typeof reason === "string"
          ? reason
          : "unhandledrejection";
    logger.error("unhandled_rejection", { message });
  });
}
