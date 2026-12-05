// Parcours de personnalisation d'un produit, en 6 étapes.
// Les choix sont gardés dans l'état de cette page : on peut revenir à une étape
// précédente sans rien perdre. En mode "modification" (?edit=<id>), la page
// reprend les choix d'une ligne déjà présente dans la commande.

import { RpcError } from "@protobuf-ts/runtime-rpc";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { useCart } from "../cart/cartContext";
import { EMPTY_CUSTOMIZATION, type Customization } from "../cart/cartTypes";
import { findDisplayByCategory } from "../categories";
import FoodImage from "../components/FoodImage";
import PriceDetails from "../components/PriceDetails";
import QuantityStepper from "../components/QuantityStepper";
import BeverageStep from "../components/customize/BeverageStep";
import IngredientsStep from "../components/customize/IngredientsStep";
import OptionsStep from "../components/customize/OptionsStep";
import StepNav from "../components/customize/StepNav";
import { formatPortion, formatPrice, unitPriceCents } from "../pricing";
import { getProduct } from "../services/catalogApi";
import type { ProductDetails } from "../types/product";

const STEPS = ["Produit", "Ingrédients", "Extras", "Sauces", "Boisson", "Récapitulatif"];
const LAST_STEP = STEPS.length - 1;
const MAX_IDENTICAL_PRODUCTS = 20; // même limite que l'Order Service

export default function CustomizePage() {
  const { productId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const cart = useCart();
  const editedItem = cart.items.find((item) => item.id === searchParams.get("edit"));

  const [details, setDetails] = useState<ProductDetails | null>(null); // null = chargement
  const [error, setError] = useState("");
  const [step, setStep] = useState(editedItem ? LAST_STEP : 0);
  const [choice, setChoice] = useState<Customization>(editedItem?.choice ?? EMPTY_CUSTOMIZATION);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    getProduct(productId)
      .then((loaded) => {
        if (active) setDetails(loaded);
      })
      .catch((reason) => {
        if (!active) return;
        const notFound = reason instanceof RpcError && reason.code === "NOT_FOUND";
        setError(notFound ? "Ce produit n'existe pas." : "Impossible de charger ce produit. Le backend (Docker) est-il démarré ?");
      });
    return () => {
      active = false;
    };
  }, [productId]);

  // Change d'étape ; si le haut du panneau est sorti de l'écran (longue liste), on y remonte.
  function goToStep(index: number) {
    setStep(index);
    if (panelRef.current && panelRef.current.getBoundingClientRect().top < 0) {
      panelRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }

  // Met à jour une partie des choix : update({ sauces: ... })
  function update(changes: Partial<Customization>) {
    setChoice((current) => ({ ...current, ...changes }));
  }

  function saveToOrder(loaded: ProductDetails) {
    if (editedItem) cart.updateItem(editedItem.id, loaded, choice);
    else cart.addItem(loaded, choice);
    navigate("/commande");
  }

  const display = details ? findDisplayByCategory(details.product.category) : undefined;

  return (
    <main className="container">
      <Link className="back-link" to={display ? `/categories/${display.slug}` : "/"}>
        ← {display ? `Nos ${display.label}` : "Toutes les catégories"}
      </Link>

      {error && <p className="status-message status-message--error page-header">{error}</p>}
      {!details && !error && <div className="customize skeleton page-header" />}

      {details && (
        <div className="customize">
          <aside className="customize__product">
            <FoodImage className="customize__image" src={details.product.imageUrl} alt={details.product.name} />
            <div className="customize__product-body">
              <h1>{details.product.name}</h1>
              <p className="customize__description">{details.product.description}</p>
              <dl className="customize__prices">
                <dt>Prix de base</dt>
                <dd>{formatPrice(details.product.basePriceCents)}</dd>
                <dt>Votre produit</dt>
                <dd className="customize__current-price">{formatPrice(unitPriceCents(details, choice))}</dd>
              </dl>
            </div>
          </aside>

          <div className="customize__panel" ref={panelRef}>
            <StepNav steps={STEPS} current={step} onSelect={goToStep} />

            <div className="customize__step">
              {step === 0 && (
                <section>
                  <h2>Votre produit de base</h2>
                  <p className="step-hint">La recette d'origine, préparée à la minute :</p>
                  <ul className="recipe-list">
                    {details.product.ingredients.map((ingredient) => (
                      <li key={ingredient.id}>
                        <span>{ingredient.name}</span>
                        <span>{formatPortion(ingredient.quantity, ingredient.unit)}</span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {step === 1 && (
                <IngredientsStep
                  ingredients={details.product.ingredients}
                  removedIds={choice.removedIngredientIds}
                  onChange={(removedIngredientIds) => update({ removedIngredientIds })}
                />
              )}

              {step === 2 && (
                <OptionsStep
                  title="Ajouter des extras"
                  hint="Plusieurs extras possibles : choisissez le nombre de portions de chacun."
                  options={details.extras}
                  selected={choice.extras}
                  onChange={(extras) => update({ extras })}
                />
              )}

              {step === 3 && (
                <OptionsStep
                  title="Choisir vos sauces"
                  hint="Plusieurs sauces possibles, par exemple Mayonnaise × 2 et Sauce algérienne × 1."
                  options={details.sauces}
                  selected={choice.sauces}
                  onChange={(sauces) => update({ sauces })}
                />
              )}

              {step === 4 && (
                <BeverageStep
                  beverages={details.beverages}
                  selected={choice.beverage}
                  onChange={(beverage) => update({ beverage })}
                />
              )}

              {step === LAST_STEP && (
                <section>
                  <h2>Récapitulatif</h2>
                  <p className="step-hint">Cliquez sur une étape ci-dessus pour modifier un choix.</p>
                  <div className="review-quantity">
                    <span>Nombre de produits identiques</span>
                    <QuantityStepper
                      value={choice.quantity}
                      min={1}
                      max={MAX_IDENTICAL_PRODUCTS}
                      label="produits identiques"
                      onChange={(quantity) => update({ quantity })}
                    />
                  </div>
                  <PriceDetails details={details} choice={choice} />
                </section>
              )}
            </div>

            <div className="customize__actions">
              {step > 0 && (
                <button type="button" className="btn btn--ghost" onClick={() => goToStep(step - 1)}>
                  ← Précédent
                </button>
              )}
              {step < LAST_STEP ? (
                <button type="button" className="btn btn--primary" onClick={() => goToStep(step + 1)}>
                  Suivant →
                </button>
              ) : (
                <button type="button" className="btn btn--primary" onClick={() => saveToOrder(details)}>
                  {editedItem ? "Mettre à jour la commande" : "Ajouter à la commande"}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
