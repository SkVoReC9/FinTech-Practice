import { Link, useLocation, useNavigate } from "react-router-dom";
import { useSession } from "../lib/useSession";

const TABS: { label: string; to?: string }[] = [
  { label: "Кредиты", to: "/" },
  { label: "Займы" },
  { label: "Ипотека" },
  { label: "Автокредит" },
  { label: "Работа с обращениями" },
  { label: "Документы" },
  { label: "Личный кабинет", to: "/profile" },
];

export function AppHeader() {
  const { session, logout } = useSession();
  const location = useLocation();
  const navigate = useNavigate();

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
        {TABS.map((tab) => {
          if (!tab.to) {
            return (
              <button
                key={tab.label}
                type="button"
                className="nav-tab"
                disabled
                title="Скоро"
              >
                {tab.label}
              </button>
            );
          }
          const active =
            tab.to === "/"
              ? location.pathname === "/"
              : location.pathname.startsWith(tab.to);
          return (
            <button
              key={tab.label}
              type="button"
              className={`nav-tab${active ? " nav-tab-active" : ""}`}
              onClick={() => navigate(tab.to!)}
            >
              {tab.label}
            </button>
          );
        })}
      </nav>
    </header>
  );
}
