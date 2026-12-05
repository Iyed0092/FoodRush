// Étapes 3 et 4 : extras ou sauces proposés avec CE produit.
// Le client choisit plusieurs options et le nombre de portions de chacune.
import { formatPortion, formatPrice } from "../../pricing";
import type { CustomizationOption } from "../../types/product";
import QuantityStepper from "../QuantityStepper";

type OptionsStepProps = {
  title: string;
  hint: string;
  options: CustomizationOption[];
  selected: Record<string, number>; // identifiant -> portions
  onChange: (selected: Record<string, number>) => void;
};

export default function OptionsStep({ title, hint, options, selected, onChange }: OptionsStepProps) {
  function setQuantity(id: string, quantity: number) {
    const next = { ...selected };
    if (quantity > 0) next[id] = quantity;
    else delete next[id]; // 0 portion = option non choisie
    onChange(next);
  }

  return (
    <section>
      <h2>{title}</h2>
      <p className="step-hint">{hint}</p>

      {options.length === 0 && <p className="status-message">Aucune option de ce type pour ce produit.</p>}

      <ul className="choice-list">
        {options.map((option) => {
          const quantity = selected[option.id] ?? 0;
          return (
            <li key={option.id} className={quantity > 0 ? "choice-row choice-row--selected" : "choice-row"}>
              <span className="choice-row__label">
                <span>
                  <strong>{option.name}</strong>
                  <small>
                    Portion de {formatPortion(option.quantity, option.unit)} · {formatPrice(option.priceCents)} · max{" "}
                    {option.maxQuantity}
                  </small>
                </span>
              </span>
              <QuantityStepper
                value={quantity}
                min={0}
                max={option.maxQuantity}
                label={option.name}
                onChange={(value) => setQuantity(option.id, value)}
              />
            </li>
          );
        })}
      </ul>
    </section>
  );
}
