import { BrowserRouter, Route, Routes } from "react-router";
import "./App.css";
import CartProvider from "./cart/CartProvider";
import SiteHeader from "./components/SiteHeader";
import CartPage from "./pages/CartPage";
import CategoriesPage from "./pages/CategoriesPage";
import CustomizePage from "./pages/CustomizePage";
import OrderConfirmationPage from "./pages/OrderConfirmationPage";
import ProductsPage from "./pages/ProductsPage";

// Un seul frontend. Les pages du menu parlent au Catalog Service,
// la validation de la commande parle à l'Order Service (toujours via Envoy).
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
        </Routes>

        <footer className="site-footer">
          FoodRush · Projet universitaire de programmation distribuée · Photos : Wikimedia Commons
        </footer>
      </CartProvider>
    </BrowserRouter>
  );
}
