import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useEffect, useState } from "react";
import { listProducts, type Product } from "../api/products";
import { useSession } from "../lib/useSession";

export type CatalogTab =
  | "credit"
  | "loan"
  | "ipoteka"
  | "autocredit";

const PRODUCT_TABS: { label: string; tab: CatalogTab }[] = [
  { label: "Кредиты", tab: "credit" },
  { label: "Займы", tab: "loan" },
  { label: "Ипотека", tab: "ipoteka" },
  { label: "Автокредит", tab: "autocredit" },
];

const DISABLED_TABS = ["Работа с обращениями", "Документы"];

export function catalogPath(tab: CatalogTab): string {
  return `/?tab=${tab}`;
}

export function catalogHomePath(): string {
  return "/";
}

export function productMatchesTab(product: Product, tab: CatalogTab): boolean {
  switch (tab) {
    case "credit":
      return product.product_type === "CREDIT" || product.product_type === "CARD";
    case "loan":
      return product.product_type === "LOAN";
    case "ipoteka":
      return product.product_type === "IPOTEKA";
    case "autocredit":
      return product.product_type === "AUTOCREDIT";
    default:
      return false;
  }
}

export function tabForProduct(product: Product): CatalogTab {
  if (product.product_type === "LOAN") return "loan";
  if (product.product_type === "IPOTEKA") return "ipoteka";
  if (product.product_type === "AUTOCREDIT") return "autocredit";
  return "credit";
}

/** null = главная без фильтра, все плитки */
export function parseCatalogTab(raw: string | null): CatalogTab | null {
  if (raw === "loan" || raw === "ipoteka" || raw === "autocredit" || raw === "credit") {
    return raw;
  }
  return null;
}

export function AppHeader() {
  const { session, logout } = useSession();
  const location = useLocation();
  const navigate = useNavigate();
  const { productId } = useParams<{ productId?: string }>();
  const [productTab, setProductTab] = useState<CatalogTab | null>(null);

  const searchTab = parseCatalogTab(
    new URLSearchParams(location.search).get("tab"),
  );

  useEffect(() => {
    if (!location.pathname.startsWith("/products/") || !productId) {
      setProductTab(null);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const items = await listProducts();
        if (cancelled) return;
        const found = items.find((p) => p.id === productId);
        setProductTab(found ? tabForProduct(found) : null);
      } catch {
        if (!cancelled) setProductTab(null);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [location.pathname, productId]);

  const activeCatalogTab: CatalogTab | null = location.pathname.startsWith("/profile")
    ? null
    : productTab ?? (location.pathname === "/" ? searchTab : null);

  return (
    <header className="site-header">
      <div className="brand-block">
        <div className="brand-row">
          <Link to={catalogHomePath()} className="brand-link">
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
        {PRODUCT_TABS.map((tab) => {
          const active = activeCatalogTab === tab.tab;
          return (
            <button
              key={tab.tab}
              type="button"
              className={`nav-tab${active ? " nav-tab-active" : ""}`}
              onClick={() => navigate(catalogPath(tab.tab))}
            >
              {tab.label}
            </button>
          );
        })}
        {DISABLED_TABS.map((label) => (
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
        <button
          type="button"
          className={`nav-tab${location.pathname.startsWith("/profile") ? " nav-tab-active" : ""}`}
          onClick={() => navigate("/profile")}
        >
          Личный кабинет
        </button>
      </nav>
    </header>
  );
}
