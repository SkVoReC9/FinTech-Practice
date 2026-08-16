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
  return (
    <header className="site-header">
      <div className="brand-block">
        <h1 className="brand">FinTech Practice</h1>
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
