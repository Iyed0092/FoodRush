// Étape 5 : une boisson facultative et sa quantité.
import type { Customization } from "../../cart/cartTypes";
import { formatPortion, formatPrice } from "../../pricing";
import type { Beverage } from "../../types/product";
import QuantityStepper from "../QuantityStepper";

type BeverageStepProps = {
  beverages: Beverage[];
  selected: Customization["beverage"];
  onChange: (beverage: Customization["beverage"]) => void;
};

export default function BeverageStep({ beverages, selected, onChange }: BeverageStepProps) {
  return (
    <section>
      <h2>Ajouter une boisson</h2>
      <p className="step-hint">Facultatif. La quantité choisie accompagne chaque produit.</p>

      <ul className="choice-list">
        <li className={selected === null ? "choice-row choice-row--selected" : "choice-row"}>
          <label className="choice-row__label">
            <input type="radio" name="beverage" checked={selected === null} onChange={() => onChange(null)} />
            <span>
              <strong>Sans boisson</strong>
            </span>
          </label>
        </li>

        {beverages.map((beverage) => {
          const isSelected = selected?.id === beverage.id;
          return (
            <li key={beverage.id} className={isSelected ? "choice-row choice-row--selected" : "choice-row"}>
              <label className="choice-row__label">
                <input
                  type="radio"
                  name="beverage"
                  checked={isSelected}
                  onChange={() => onChange({ id: beverage.id, quantity: 1 })}
                />
                <span>
                  <strong>{beverage.name}</strong>
                  <small>
                    {formatPortion(beverage.quantity, beverage.unit)} · {formatPrice(beverage.priceCents)}
                  </small>
                </span>
              </label>
              {isSelected && selected && (
                <QuantityStepper
                  value={selected.quantity}
                  min={1}
                  max={beverage.maxQuantity}
                  label={beverage.name}
                  onChange={(quantity) => onChange({ id: beverage.id, quantity })}
                />
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
