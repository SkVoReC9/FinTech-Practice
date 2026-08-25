import { useEffect, useState } from "react";
import { listProducts, type Product } from "../api/products";
import { BankLogos } from "../components/BankLogos";
import { ProductOfferList } from "../components/ProductOfferList";

export function CatalogPage() {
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

  return (
    <>
      <BankLogos />
      {loading ? <p className="status-line">Загрузка продуктов…</p> : null}
      {loadError ? <div className="error-box">{loadError}</div> : null}
      {!loading && !loadError ? <ProductOfferList products={products} /> : null}
    </>
  );
}
