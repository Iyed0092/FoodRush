// Étape 7 : la commande en cours. Le client peut modifier ou retirer chaque
// produit personnalisé, puis valider : la commande est envoyée à
// l'Order Service, puis réglée sur la page de paiement.

import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { useCart } from "../cart/cartContext";
import { toOrderItemRequest } from "../cart/cartTypes";
import FoodImage from "../components/FoodImage";
import PriceDetails from "../components/PriceDetails";
import { formatPrice, unitPriceCents } from "../pricing";
import { createOrder, orderErrorMessage } from "../services/orderApi";

export default function CartPage() {
  const { items, removeItem, clear } = useCart();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const estimatedTotal = items.reduce(
    (total, item) => total + unitPriceCents(item.details, item.choice) * item.choice.quantity,
    0,
  );

  async function submitOrder() {
    setSubmitting(true);
    setError("");
    try {
      const order = await createOrder(items.map(toOrderItemRequest));
      clear();
      navigate(`/commandes/${order.id}/paiement`);
    } catch (reason) {
      setError(orderErrorMessage(reason));
      setSubmitting(false);
    }
  }

  return (
    <main className="container">
      <Link className="back-link" to="/">
        ← Continuer mes achats
      </Link>

      <section className="page-header">
        <h1>Ma commande</h1>
        <p>Vérifiez, modifiez ou retirez vos produits avant de valider.</p>
      </section>

      {items.length === 0 ? (
        <p className="status-message">
          Votre commande est vide. <Link to="/">Découvrir le menu</Link>
        </p>
      ) : (
        <div className="order-layout">
          <ul className="order-items">
            {items.map((item) => (
              <li key={item.id} className="order-item">
                <FoodImage className="order-item__image" src={item.details.product.imageUrl} alt="" />
                <div className="order-item__body">
                  <h3>
                    {item.choice.quantity} × {item.details.product.name}
                  </h3>
                  <PriceDetails details={item.details} choice={item.choice} />
                  <div className="order-item__actions">
                    <Link className="btn btn--ghost" to={`/produits/${item.details.product.id}?edit=${item.id}`}>
                      Modifier
                    </Link>
                    <button type="button" className="btn btn--danger" onClick={() => removeItem(item.id)}>
                      Retirer
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>

          <aside className="order-summary">
            <h2>Total estimé</h2>
            <p className="order-summary__total">{formatPrice(estimatedTotal)}</p>
            <p className="step-hint">Le prix définitif est calculé par le serveur à partir des prix du Catalogue.</p>
            {error && <p className="status-message status-message--error">{error}</p>}
            <button type="button" className="btn btn--primary btn--block" disabled={submitting} onClick={submitOrder}>
              {submitting ? "Envoi en cours…" : "Valider et payer"}
            </button>
          </aside>
        </div>
      )}
    </main>
  );
}
