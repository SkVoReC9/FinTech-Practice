import { useEffect, useState } from "react";
import { listProducts, type Product } from "./api/products";
import { AppHeader } from "./components/AppHeader";
import { ApplicationAccepted } from "./components/ApplicationAccepted";
import { ApplicationForm } from "./components/ApplicationForm";
import { BankLogos } from "./components/BankLogos";
import { ProductOfferList } from "./components/ProductOfferList";

type View =
  | { kind: "catalog" }
  | { kind: "form"; product: Product }
  | { kind: "accepted" };

export default function App() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState<View>({ kind: "catalog" });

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
    <div className="app-shell">
      <AppHeader />
      <BankLogos />

      {view.kind === "catalog" ? (
        <>
          {loading ? <p className="status-line">Загрузка продуктов…</p> : null}
          {loadError ? <div className="error-box">{loadError}</div> : null}
          {!loading && !loadError ? (
            <ProductOfferList
              products={products}
              onApply={(product) => setView({ kind: "form", product })}
            />
          ) : null}
        </>
      ) : null}

      {view.kind === "form" ? (
        <ApplicationForm
          product={view.product}
          onCancel={() => setView({ kind: "catalog" })}
          onAccepted={() => setView({ kind: "accepted" })}
        />
      ) : null}

      {view.kind === "accepted" ? (
        <ApplicationAccepted onBack={() => setView({ kind: "catalog" })} />
      ) : null}
    </div>
  );
}
