import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { listProducts, type Product } from "../api/products";
import { BankLogos } from "../components/BankLogos";
import {
  parseCatalogTab,
  productMatchesTab,
  type CatalogTab,
} from "../components/AppHeader";
import { ProductOfferList } from "../components/ProductOfferList";

const TAB_TITLE: Record<CatalogTab, string> = {
  credit: "Кредиты и карты",
  loan: "Займы",
  ipoteka: "Ипотека",
  autocredit: "Автокредит",
};

export function CatalogPage() {
  const [searchParams] = useSearchParams();
  const tab = parseCatalogTab(searchParams.get("tab"));
  const [products, setProducts] = useState<Product[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const items = await listProducts();
        if (!cancelled) setProducts(items);
      } catch (err) {
        if (!cancelled) {
          setLoadError(
            err instanceof Error ? err.message : "Не удалось загрузить продукты",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(() => {
    if (!tab) return products;
    return products.filter((p) => productMatchesTab(p, tab));
  }, [products, tab]);

  return (
    <>
      <BankLogos />
      <p className="catalog-tab-label">
        {tab ? TAB_TITLE[tab] : "Все продукты"}
      </p>
      {loading ? <p className="status-line">Загрузка продуктов…</p> : null}
      {loadError ? <div className="error-box">{loadError}</div> : null}
      {!loading && !loadError && filtered.length === 0 ? (
        <p className="status-line">В этом разделе пока нет продуктов.</p>
      ) : null}
      {!loading && !loadError && filtered.length > 0 ? (
        <ProductOfferList products={filtered} />
      ) : null}
    </>
  );
}
