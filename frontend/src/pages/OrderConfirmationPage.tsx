// Confirmation : la commande telle qu'elle a été ENREGISTRÉE par l'Order Service
// (GetOrder). Les prix affichés sont ceux figés dans la commande ; les noms des
// produits et options sont demandés au Catalogue, car la commande ne stocke que leurs identifiants.

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import FoodImage from "../components/FoodImage";
import { formatPrice } from "../pricing";
import { getProduct } from "../services/catalogApi";
import { getOrder, orderErrorMessage } from "../services/orderApi";
import { getPaymentByOrder } from "../services/paymentApi";
import { OrderStatus, type Order } from "../types/order";
import { PaymentStatus, type Payment } from "../types/payment";
import type { ProductDetails } from "../types/product";

const STATUS_LABELS: Record<number, string> = {
  [OrderStatus.AWAITING_PAYMENT]: "En attente de paiement",
  [OrderStatus.PAID]: "Payée",
  [OrderStatus.PAYMENT_FAILED]: "Paiement refusé",
};

function paymentDisplay(order: Order, payment: Payment | null): { style: string; text: string } {
  if (order.status === OrderStatus.PAID) {
    const card = payment?.cardLast4 ? ` ${payment.cardBrand} •••• ${payment.cardLast4}` : "";
    return { style: "paid", text: `✓ Paiement accepté.${card}` };
  }
  // Le Payment Service a répondu, mais l'événement n'est pas encore arrivé à l'Order Service.
  if (payment?.status === PaymentStatus.SUCCEEDED) {
    return { style: "pending", text: "Paiement accepté, confirmation de la commande en cours…" };
  }
  if (order.status === OrderStatus.PAYMENT_FAILED || payment?.failureReason) {
    return { style: "failed", text: `✗ Paiement refusé. ${payment?.failureReason ?? ""}` };
  }
  return { style: "pending", text: "En attente de votre paiement." };
}

const POLL_INTERVAL_MS = 1500;
const MAX_POLLS = 40; // environ une minute

function nameOf(options: { id: string; name: string }[] | undefined, id: string) {
  return options?.find((option) => option.id === id)?.name ?? id;
}

export default function OrderConfirmationPage() {
  const { orderId = "" } = useParams();
  const [order, setOrder] = useState<Order | null>(null);
  const [catalog, setCatalog] = useState<Record<string, ProductDetails>>({});
  const [error, setError] = useState("");
  const [payment, setPayment] = useState<Payment | null>(null);
  const orderIsPaid = order?.status === OrderStatus.PAID;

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

  // Le résultat du paiement arrive à l'Order Service par événement : on relit la commande
  // et son paiement jusqu'à ce qu'elle soit payée.
  useEffect(() => {
    if (orderIsPaid) return;
    let active = true;
    let polls = 0;
    const refresh = () => {
      getPaymentByOrder(orderId)
        .then((loaded) => active && setPayment(loaded))
        .catch(() => {}); // pas encore créé ou coupure passagère : nouvel essai au prochain passage
      if (polls > 0) {
        getOrder(orderId)
          .then((loaded) => active && setOrder(loaded))
          .catch(() => {});
      }
      polls += 1;
      if (polls >= MAX_POLLS) clearInterval(timer);
    };
    const timer = setInterval(refresh, POLL_INTERVAL_MS);
    refresh();
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [orderId, orderIsPaid]);

  const display = order && paymentDisplay(order, payment);

  return (
    <main className="container">
      <Link className="back-link" to="/">
        ← Retour au menu
      </Link>

      {error && <p className="status-message status-message--error page-header">{error}</p>}
      {!order && !error && <p className="status-message page-header">Chargement de la commande…</p>}

      {order && display && (
        <>
          <section className="page-header confirmation">
            <span className="eyebrow">✓ Commande enregistrée</span>
            <h1>{orderIsPaid ? "Merci pour votre commande !" : "Votre commande"}</h1>
            <p>
              N° <code>{order.id}</code> · {new Date(order.createdAt).toLocaleString("fr-FR")} ·{" "}
              <strong>{STATUS_LABELS[order.status] ?? "Statut inconnu"}</strong>
            </p>
            <p role="status" className={`payment-status payment-status--${display.style}`}>
              {display.text}
            </p>
            {payment?.status === PaymentStatus.PENDING && (
              <p>
                <Link className="btn btn--primary" to={`/commandes/${order.id}/paiement`}>
                  {payment.failureReason ? "Réessayer le paiement" : "Payer ma commande"}
                </Link>
              </p>
            )}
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
