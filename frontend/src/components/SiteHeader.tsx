import { Link } from "react-router";
import { useCart } from "../cart/cartContext";

export default function SiteHeader() {
  const { items } = useCart();
  const productCount = items.reduce((total, item) => total + item.choice.quantity, 0);

  return (
    <header className="site-header">
      <div className="site-header__inner">
        <Link to="/" className="logo">
          <span className="logo__mark">F</span>
          <span>
            Food<span className="logo__accent">Rush</span>
          </span>
        </Link>

        <Link to="/commande" className="cart-link">
          Ma commande
          <span className="cart-link__count" aria-label={`${productCount} produit(s)`}>
            {productCount}
          </span>
        </Link>
      </div>
    </header>
  );
}
