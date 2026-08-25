import type { ReactNode } from "react";

export type MfoId = "zaimer" | "moneyman" | "webbankir" | "dobrozaym" | "turbo";

export type MfoDef = {
  id: MfoId;
  name: string;
  mark: ReactNode;
};

function ZaimerMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#5B4BFF" />
      <path
        d="M10 22V10h3.2l4.2 7.2V10H21v12h-3.2l-4.2-7.2V22H10z"
        fill="#fff"
      />
    </svg>
  );
}

function MoneyManMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#00A651" />
      <circle cx="16" cy="16" r="8" fill="none" stroke="#fff" strokeWidth="2.2" />
      <path d="M16 11v10M12.5 14.5h7M12.5 17.5h7" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

function WebbankirMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#FF6A00" />
      <path
        d="M8 21l4-10h3.2L19 18.5 22.8 11H26L20.2 21h-3.1L13.3 14 9.5 21H8z"
        fill="#fff"
      />
    </svg>
  );
}

function DobrozaymMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#2E8B57" />
      <path
        d="M10 20.5c2.2 2.4 5.8 3.2 8.8 1.4 1.5-.9 2.6-2.3 3.2-3.9"
        fill="none"
        stroke="#fff"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <circle cx="13" cy="13" r="2" fill="#FFD166" />
    </svg>
  );
}

function TurboMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#1A1A2E" />
      <path d="M8 17h9l-2 7 11-12h-9l2-7L8 17z" fill="#FF3D71" />
    </svg>
  );
}

export const MFOS: MfoDef[] = [
  { id: "zaimer", name: "Займер", mark: <ZaimerMark /> },
  { id: "moneyman", name: "MoneyMan", mark: <MoneyManMark /> },
  { id: "webbankir", name: "Webbankir", mark: <WebbankirMark /> },
  { id: "dobrozaym", name: "Доброзайм", mark: <DobrozaymMark /> },
  { id: "turbo", name: "Турбозайм", mark: <TurboMark /> },
];

export function getMfo(id: MfoId): MfoDef {
  const mfo = MFOS.find((m) => m.id === id);
  if (!mfo) throw new Error(`Unknown MFO: ${id}`);
  return mfo;
}
