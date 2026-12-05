// Confirmation : la commande telle qu'elle a été ENREGISTRÉE par l'Order Service
// (GetOrder). Les prix affichés sont ceux figés dans la commande ; les noms des
// produits et options sont demandés au Catalogue, car la commande ne stocke que leurs identifiants.

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import FoodImage from "../components/FoodImage";
import { formatPrice } from "../pricing";
import { getProduct } from "../services/catalogApi";
import { getOrder, orderErrorMessage } from "../services/orderApi";
import { OrderStatus, type Order } from "../types/order";
import type { ProductDetails } from "../types/product";

const STATUS_LABELS: Record<number, string> = {
  [OrderStatus.PENDING_PAYMENT]: "En attente de paiement",
};

function nameOf(options: { id: string; name: string }[] | undefined, id: string) {
  return options?.find((option) => option.id === id)?.name ?? id;
}

export default function OrderConfirmationPage() {
  const { orderId = "" } = useParams();
  const [order, setOrder] = useState<Order | null>(null);
  const [catalog, setCatalog] = useState<Record<string, ProductDetails>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getOrder(orderId)
      .then(async (loaded) => {
        if (!active) return;
        setOrder(loaded);
        // Un appel au Catalogue par produit différent, pour afficher les noms.
        const productIds = [...new Set(loaded.items.map((item) => item.baseProduct?.baseProductId ?? ""))];
        const products = await Promise.all(productIds.map((id) => getProduct(id).catch(() => null)));
        if (active) {
          setCatalog(Object.fromEntries(products.filter((p) => p !== null).map((p) => [p.product.id, p])));
        }
      })
      .catch((reason) => {
        if (active) setError(orderErrorMessage(reason));
      });
    return () => {
      active = false;
    };
  }, [orderId]);

  return (
    <main className="container">
      <Link className="back-link" to="/">
        ← Retour au menu
      </Link>

      {error && <p className="status-message status-message--error page-header">{error}</p>}
      {!order && !error && <p className="status-message page-header">Chargement de la commande…</p>}

      {order && (
        <>
          <section className="page-header confirmation">
            <span className="eyebrow">✓ Commande enregistrée</span>
            <h1>Merci pour votre commande !</h1>
            <p>
              N° <code>{order.id}</code> · {new Date(order.createdAt).toLocaleString("fr-FR")} ·{" "}
              <strong>{STATUS_LABELS[order.status] ?? "Statut inconnu"}</strong>
            </p>
          </section>

          <ul className="order-items">
            {order.items.map((item) => {
              const base = item.baseProduct!;
              const details = catalog[base.baseProductId];
              const ingredients = details?.product.ingredients;
              return (
                <li key={item.id} className="order-item">
                  <FoodImage className="order-item__image" src={details?.product.imageUrl ?? ""} alt="" />
                  <div className="order-item__body">
                    <h3>
                      {base.quantity} × {details?.product.name ?? base.baseProductId}
                    </h3>
                    <div className="price-details">
                      {item.removedIngredientIds.length > 0 && (
                        <p className="price-details__removed">
                          Sans : {item.removedIngredientIds.map((id) => nameOf(ingredients, id)).join(", ")}
                        </p>
                      )}
                      <table>
                        <tbody>
                          <tr>
                            <td>Produit de base</td>
                            <td>{formatPrice(base.unitPriceCents)}</td>
                          </tr>
                          {item.extras.map((extra) => (
                            <tr key={extra.extraId}>
                              <td>
                                Extra : {nameOf(details?.extras, extra.extraId)} × {extra.quantity}
                              </td>
                              <td>{formatPrice(extra.quantity * extra.unitPriceCents)}</td>
                            </tr>
                          ))}
                          {item.sauces.map((sauce) => (
                            <tr key={sauce.sauceId}>
                              <td>
                                Sauce : {nameOf(details?.sauces, sauce.sauceId)} × {sauce.quantity}
                              </td>
                              <td>{formatPrice(sauce.quantity * sauce.unitPriceCents)}</td>
                            </tr>
                          ))}
                          {item.beverage && (
                            <tr>
                              <td>
                                Boisson : {nameOf(details?.beverages, item.beverage.beverageId)} × {item.beverage.quantity}
                              </td>
                              <td>{formatPrice(item.beverage.quantity * item.beverage.unitPriceCents)}</td>
                            </tr>
                          )}
                          <tr className="price-details__total">
                            <td>Total de la ligne (× {base.quantity})</td>
                            <td>{formatPrice(item.totalPriceCents)}</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>

          <p className="order-summary order-summary--inline">
            Total de la commande : <strong>{formatPrice(order.totalPriceCents)}</strong>
            <span className="step-hint">Prix calculés et enregistrés par l'Order Service.</span>
          </p>
        </>
      )}
    </main>
  );
}
