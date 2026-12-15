import { BrowserRouter, Link, Route, Routes } from "react-router";
import "./App.css";
import CartProvider from "./cart/CartProvider";
import SiteHeader from "./components/SiteHeader";
import AdminPage from "./pages/AdminPage";
import CartPage from "./pages/CartPage";
import CategoriesPage from "./pages/CategoriesPage";
import CustomizePage from "./pages/CustomizePage";
import OrderConfirmationPage from "./pages/OrderConfirmationPage";
import PaymentPage from "./pages/PaymentPage";
import ProductsPage from "./pages/ProductsPage";

// Un seul frontend. Les pages du menu parlent au Catalog Service,
// la commande parle à l'Order Service, le paiement au Payment Service et l'espace
// administration à l'Admin Service (toujours via Envoy).
export default function App() {
  return (
    <BrowserRouter>
      <CartProvider>
        <SiteHeader />

        <Routes>
          <Route path="/" element={<CategoriesPage />} />
          <Route path="/categories/:category" element={<ProductsPage />} />
          <Route path="/produits/:productId" element={<CustomizePage />} />
          <Route path="/commande" element={<CartPage />} />
          <Route path="/commandes/:orderId" element={<OrderConfirmationPage />} />
          <Route path="/commandes/:orderId/paiement" element={<PaymentPage />} />
          <Route path="/admin" element={<AdminPage view="products" />} />
          <Route path="/admin/rentabilite" element={<AdminPage view="profit" />} />
        </Routes>

        <footer className="site-footer">
          FoodRush · Projet universitaire de programmation distribuée · Photos : Wikimedia Commons ·{" "}
          <Link to="/admin">Espace administration</Link>
        </footer>
      </CartProvider>
    </BrowserRouter>
  );
}
