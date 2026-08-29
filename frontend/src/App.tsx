import { Route, Routes } from "react-router-dom";
import { AppHeader } from "./components/AppHeader";
import { ApplicationDetailPage } from "./pages/ApplicationDetailPage";
import { CatalogPage } from "./pages/CatalogPage";
import { ProductFormPage } from "./pages/ProductFormPage";
import { ProfilePage } from "./pages/ProfilePage";

export default function App() {
  return (
    <div className="app-shell">
      <AppHeader />
      <Routes>
        <Route path="/" element={<CatalogPage />} />
        <Route path="/products/:productId" element={<ProductFormPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route
          path="/profile/applications/:applicationId"
          element={<ApplicationDetailPage />}
        />
      </Routes>
    </div>
  );
}
