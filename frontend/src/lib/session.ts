export type Session = {
  userId: string;
  email: string;
  fullName: string;
  clientId: string;
  /** Reserved for future JWT; null for now — plug token into accessToken later */
  accessToken: string | null;
};

const SESSION_KEY = "fintech_session";
export const SESSION_CHANGE_EVENT = "fintech-session-change";

function notifySessionChange(): void {
  window.dispatchEvent(new Event(SESSION_CHANGE_EVENT));
}

export function getSession(): Session | null {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Session;
    if (
      typeof parsed?.userId !== "string" ||
      typeof parsed?.email !== "string" ||
      typeof parsed?.fullName !== "string" ||
      typeof parsed?.clientId !== "string"
    ) {
      return null;
    }
    return {
      userId: parsed.userId,
      email: parsed.email,
      fullName: parsed.fullName,
      clientId: parsed.clientId,
      accessToken: parsed.accessToken ?? null,
    };
  } catch {
    return null;
  }
}

export function setSession(session: Session): void {
  localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  notifySessionChange();
}

export function clearSession(): void {
  localStorage.removeItem(SESSION_KEY);
  notifySessionChange();
}

export function sessionFromUser(
  user: {
    id: string;
    email: string;
    full_name: string;
    client_id: string;
  },
  accessToken: string | null = null,
): Session {
  return {
    userId: user.id,
    email: user.email,
    fullName: user.full_name,
    clientId: user.client_id,
    accessToken,
  };
}
