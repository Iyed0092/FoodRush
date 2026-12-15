// Paiement d'une commande. Le montant vient du backend (Payment Service), qui l'a reçu
// de l'Order Service par événement Redis : la page ne l'envoie jamais.

import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import {
  EMPTY_CARD,
  formatCardNumber,
  formatCvv,
  formatExpiry,
  validateCard,
  type CardErrors,
  type CardForm,
} from "../cardValidation";
import { formatPrice } from "../pricing";
import { getProduct } from "../services/catalogApi";
import { getOrder, orderErrorMessage } from "../services/orderApi";
import { getPaymentByOrder, isInvalidCardError, paymentErrorMessage, submitPayment } from "../services/paymentApi";
import { OrderStatus, type Order } from "../types/order";
import { PaymentStatus, type Payment } from "../types/payment";

const RETRY_INTERVAL_MS = 1000;

const FORMATTERS: Record<keyof CardForm, (value: string) => string> = {
  holder: (value) => value,
  number: formatCardNumber,
  expiry: formatExpiry,
  cvv: formatCvv,
};

interface CardFieldProps {
  name: keyof CardForm;
  label: string;
  placeholder: string;
  type?: "text" | "password";
  numeric?: boolean;
  card: CardForm;
  errors: CardErrors;
  disabled: boolean;
  onChange: (name: keyof CardForm, value: string) => void;
}

function CardField({ name, label, placeholder, type = "text", numeric, card, errors, disabled, onChange }: CardFieldProps) {
  const error = errors[name];
  return (
    <div className="card-field">
      <label htmlFor={`card-${name}`}>{label}</label>
      {/* autoComplete="off" : en mode démo, le navigateur ne doit pas proposer une vraie carte. */}
      <input
        id={`card-${name}`}
        type={type}
        inputMode={numeric ? "numeric" : "text"}
        autoComplete="off"
        maxLength={name === "holder" ? 100 : undefined}
        placeholder={placeholder}
        value={card[name]}
        disabled={disabled}
        aria-invalid={error !== undefined}
        aria-describedby={error ? `card-${name}-error` : undefined}
        onChange={(event) => onChange(name, event.target.value)}
      />
      {error && (
        <span id={`card-${name}-error`} className="card-field__error">
          {error}
        </span>
      )}
    </div>
  );
}

export default function PaymentPage() {
  const { orderId = "" } = useParams();
  const navigate = useNavigate();
  const [order, setOrder] = useState<Order | null>(null);
  const [names, setNames] = useState<Record<string, string>>({});
  const [payment, setPayment] = useState<Payment | null>(null);
  const [card, setCard] = useState<CardForm>(EMPTY_CARD);
  const [errors, setErrors] = useState<CardErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getOrder(orderId)
      .then(async (loaded) => {
        if (!active) return;
        setOrder(loaded);
        const ids = [...new Set(loaded.items.map((item) => item.baseProduct?.baseProductId ?? ""))];
        const products = await Promise.all(ids.map((id) => getProduct(id).catch(() => null)));
        if (active) {
          setNames(Object.fromEntries(products.filter((p) => p !== null).map((p) => [p.product.id, p.product.name])));
        }
      })
      .catch((reason) => {
        if (active) setError(orderErrorMessage(reason));
      });
    return () => {
      active = false;
    };
  }, [orderId]);

  // Le paiement est créé par un événement : on le demande jusqu'à ce qu'il existe.
  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const load = () => {
      getPaymentByOrder(orderId)
        .then((loaded) => {
          if (active) setPayment(loaded);
        })
        .catch(() => {
          if (active) timer = setTimeout(load, RETRY_INTERVAL_MS);
        });
    };
    load();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [orderId]);

  function changeField(name: keyof CardForm, value: string) {
    setCard((current) => ({ ...current, [name]: FORMATTERS[name](value) }));
    setErrors((current) => ({ ...current, [name]: undefined }));
  }

  async function pay(event: FormEvent) {
    event.preventDefault();
    const found = validateCard(card);
    setErrors(found);
    setError("");
    if (Object.keys(found).length > 0) return;

    setSubmitting(true);
    try {
      const result = await submitPayment(orderId, card);
      setPayment(result);
      // Refusée : on garde le nom, mais on oublie le numéro et le CVV.
      setCard({ ...EMPTY_CARD, holder: card.holder });
      if (result.status === PaymentStatus.SUCCEEDED) navigate(`/commandes/${orderId}`, { replace: true });
    } catch (reason) {
      setError(paymentErrorMessage(reason));
      // Réponse perdue ou paiement déjà réglé : l'état réel est celui du serveur.
      if (!isInvalidCardError(reason)) {
        const actual = await getPaymentByOrder(orderId).catch(() => null);
        if (actual) setPayment(actual);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (order?.status === OrderStatus.PAID || payment?.status === PaymentStatus.SUCCEEDED) {
    return <Navigate to={`/commandes/${orderId}`} replace />;
  }

  const refusedForGood = payment?.status === PaymentStatus.FAILED;
  const fieldProps = { card, errors, disabled: submitting, onChange: changeField };

  return (
    <main className="container">
      <Link className="back-link" to={`/commandes/${orderId}`}>
        ← Voir ma commande
      </Link>

      <section className="page-header">
        <h1>Paiement</h1>
        <p>Votre commande est enregistrée. Réglez-la pour la confirmer.</p>
      </section>

      {!order && error && <p className="status-message status-message--error">{error}</p>}
      {!order && !error && <p className="status-message">Chargement de la commande…</p>}

      {order && (
        <div className="order-layout">
          <div className="payment-main">
            <div role="status" aria-live="polite">
              {submitting && <p className="payment-status payment-status--pending">Paiement en cours de traitement…</p>}
              {!submitting && error && <p className="payment-status payment-status--failed">✗ {error}</p>}
              {!submitting && !error && payment?.failureReason && (
                <p className="payment-status payment-status--failed">
                  ✗ Paiement refusé. {payment.failureReason}
                  {!refusedForGood && " Vous pouvez réessayer avec une autre carte."}
                </p>
              )}
            </div>

            {refusedForGood ? (
              <p className="status-message">
                Cette commande ne peut pas être payée. <Link to="/">Composer une nouvelle commande</Link>
              </p>
            ) : (
              <form className="card-form" onSubmit={pay} noValidate>
                <CardField name="holder" label="Titulaire de la carte" placeholder="Camille Martin" {...fieldProps} />
                <CardField name="number" label="Numéro de carte" placeholder="4242 4242 4242 4242" numeric {...fieldProps} />
                <div className="card-form__row">
                  <CardField name="expiry" label="Expiration (MM/AA)" placeholder="12/30" numeric {...fieldProps} />
                  <CardField name="cvv" label="CVV" placeholder="•••" type="password" numeric {...fieldProps} />
                </div>
                <button type="submit" className="btn btn--primary btn--block" disabled={submitting || !payment}>
                  {submitting && "Paiement en cours…"}
                  {!submitting && !payment && "Préparation du paiement…"}
                  {!submitting && payment && `${payment.failureReason ? "Réessayer" : "Payer"} ${formatPrice(payment.amountCents)}`}
                </button>
              </form>
            )}

            <aside className="demo-box">
              <h2>Mode démo</h2>
              <p>Le paiement est simulé : n'entrez jamais une vraie carte. Date future et CVV au choix.</p>
              <ul>
                <li>
                  <code>4242 4242 4242 4242</code> Visa acceptée
                </li>
                <li>
                  <code>5555 5555 5555 4444</code> Mastercard acceptée
                </li>
                <li>
                  <code>4000 0000 0000 0002</code> Visa refusée
                </li>
              </ul>
              <p>Au-dessus de 500 €, le paiement est toujours refusé.</p>
            </aside>
          </div>

          <aside className="order-summary">
            <h2>Récapitulatif</h2>
            <ul className="payment-lines">
              {order.items.map((item) => (
                <li key={item.id}>
                  <span>
                    {item.baseProduct?.quantity} × {names[item.baseProduct?.baseProductId ?? ""] ?? item.baseProduct?.baseProductId}
                  </span>
                  <span>{formatPrice(item.totalPriceCents)}</span>
                </li>
              ))}
            </ul>
            <p className="order-summary__total">{formatPrice(payment?.amountCents ?? order.totalPriceCents)}</p>
            <p className="step-hint">Montant calculé par le serveur.</p>
          </aside>
        </div>
      )}
    </main>
  );
}
