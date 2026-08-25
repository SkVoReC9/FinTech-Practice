import { BANKS } from "./bankMarks";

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
