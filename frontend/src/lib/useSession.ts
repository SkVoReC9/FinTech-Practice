import { useEffect, useState } from "react";
import {
  SESSION_CHANGE_EVENT,
  clearSession,
  getSession,
  type Session,
} from "../lib/session";
import { logger } from "../lib/logger";

export function useSession(): {
  session: Session | null;
  logout: () => void;
} {
  const [session, setSessionState] = useState<Session | null>(() => getSession());

  useEffect(() => {
    const sync = () => setSessionState(getSession());
    window.addEventListener(SESSION_CHANGE_EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(SESSION_CHANGE_EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  return {
    session,
    logout: () => {
      logger.info("ui_logout");
      clearSession();
    },
  };
}
