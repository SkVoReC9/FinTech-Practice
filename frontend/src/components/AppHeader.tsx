import { Link } from "react-router-dom";
import { useSession } from "../lib/useSession";

const TABS = [
  "Кредиты",
  "Займы",
  "Ипотека",
  "Автокредит",
  "Работа с обращениями",
  "Документы",
  "Личный кабинет",
] as const;

export function AppHeader() {
  const { session, logout } = useSession();

  return (
    <header className="site-header">
      <div className="brand-block">
        <div className="brand-row">
          <Link to="/" className="brand-link">
            <h1 className="brand">FinTech Practice</h1>
          </Link>
          {session ? (
            <div className="session-bar">
              <span className="session-email" title={session.fullName}>
                {session.email}
              </span>
              <button type="button" className="btn btn-ghost btn-sm" onClick={logout}>
                Выйти
              </button>
            </div>
          ) : null}
        </div>
        <p className="tagline">Подбор кредита и займа для практики QA</p>
      </div>
      <nav className="nav-tabs" aria-label="Разделы">
        {TABS.map((label) => (
          <button
            key={label}
            type="button"
            className="nav-tab"
            disabled
            title="Скоро"
          >
            {label}
          </button>
        ))}
      </nav>
    </header>
  );
}
