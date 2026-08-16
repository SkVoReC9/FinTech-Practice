import type { ReactNode } from "react";

type BankDef = {
  id: string;
  name: string;
  mark: ReactNode;
};

function SberMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <circle cx="16" cy="16" r="15" fill="#21A038" />
      <path
        d="M8 17.5c3.2 3.8 8.2 5.2 12.8 2.6 1.2-.7 2.2-1.7 2.9-2.9"
        fill="none"
        stroke="#fff"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

function VtbMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#009FDF" />
      <path d="M7 10h5l4 12 4-12h5L17 24h-2L7 10z" fill="#fff" />
    </svg>
  );
}

function GazpromMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#0065A3" />
      <circle cx="16" cy="16" r="8" fill="none" stroke="#fff" strokeWidth="2" />
      <circle cx="16" cy="16" r="3" fill="#fff" />
    </svg>
  );
}

function AlfaMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#EF3124" />
      <path d="M16 7l7 18h-4.2l-1.2-3.2h-3.2L13.2 25H9L16 7z" fill="#fff" />
      <rect x="12.8" y="18.5" width="6.4" height="2" fill="#EF3124" />
    </svg>
  );
}

function TBankMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="6" fill="#FFDD2D" />
      <path d="M9 11h14v3.2H18.2V23h-4.4V14.2H9V11z" fill="#333" />
    </svg>
  );
}

function RshbMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#1B4D3E" />
      <path
        d="M16 7c-3 4-7 6.5-7 11a7 7 0 0014 0c0-4.5-4-7-7-11z"
        fill="#F5C518"
      />
    </svg>
  );
}

function SovcomMark() {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="4" fill="#0B3B7A" />
      <circle cx="16" cy="16" r="7" fill="none" stroke="#F2A900" strokeWidth="3" />
      <circle cx="16" cy="16" r="2.5" fill="#F2A900" />
    </svg>
  );
}

const BANKS: BankDef[] = [
  { id: "sber", name: "Сбер", mark: <SberMark /> },
  { id: "vtb", name: "ВТБ", mark: <VtbMark /> },
  { id: "gazprom", name: "Газпромбанк", mark: <GazpromMark /> },
  { id: "alfa", name: "Альфа-Банк", mark: <AlfaMark /> },
  { id: "tbank", name: "Т-Банк", mark: <TBankMark /> },
  { id: "rshb", name: "Россельхозбанк", mark: <RshbMark /> },
  { id: "sovcom", name: "Совкомбанк", mark: <SovcomMark /> },
];

export function BankLogos() {
  return (
    <section className="bank-strip" aria-label="Банки-партнёры">
      <p className="bank-strip-label">Партнёры</p>
      {BANKS.map((bank) => (
        <div key={bank.id} className="bank-mark" title={bank.name}>
          {bank.mark}
          <span>{bank.name}</span>
        </div>
      ))}
    </section>
  );
}
