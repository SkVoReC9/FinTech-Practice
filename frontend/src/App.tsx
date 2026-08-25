import { Route, Routes } from "react-router-dom";
import { AppHeader } from "./components/AppHeader";
import { CatalogPage } from "./pages/CatalogPage";
import { ProductFormPage } from "./pages/ProductFormPage";

export default function App() {
  return (
    <div className="app-shell">
      <AppHeader />
      <Routes>
        <Route path="/" element={<CatalogPage />} />
        <Route path="/products/:productId" element={<ProductFormPage />} />
      </Routes>
    </div>
  );
}
