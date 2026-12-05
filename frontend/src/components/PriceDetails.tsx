// Détail du prix d'un produit personnalisé (récapitulatif et page commande).
import type { Customization } from "../cart/cartTypes";
import { formatPrice, unitPriceCents } from "../pricing";
import type { CustomizationOption, ProductDetails } from "../types/product";

type Line = { label: string; cents: number };

function optionLines(selected: Record<string, number>, options: CustomizationOption[], prefix: string): Line[] {
  return options
    .filter((option) => selected[option.id])
    .map((option) => ({
      label: `${prefix} ${option.name} × ${selected[option.id]}`,
      cents: selected[option.id] * option.priceCents,
    }));
}

export default function PriceDetails({ details, choice }: { details: ProductDetails; choice: Customization }) {
  const removed = details.product.ingredients.filter((item) => choice.removedIngredientIds.includes(item.id));
  const beverage = details.beverages.find((option) => option.id === choice.beverage?.id);
  const unitPrice = unitPriceCents(details, choice);
  const plural = choice.quantity > 1 ? "s" : "";

  const lines: Line[] = [
    { label: details.product.name, cents: details.product.basePriceCents },
    ...optionLines(choice.extras, details.extras, "Extra :"),
    ...optionLines(choice.sauces, details.sauces, "Sauce :"),
  ];
  if (beverage && choice.beverage) {
    lines.push({
      label: `Boisson : ${beverage.name} × ${choice.beverage.quantity}`,
      cents: choice.beverage.quantity * beverage.priceCents,
    });
  }

  return (
    <div className="price-details">
      {removed.length > 0 && (
        <p className="price-details__removed">Sans : {removed.map((item) => item.name).join(", ")}</p>
      )}
      <table>
        <tbody>
          {lines.map((line) => (
            <tr key={line.label}>
              <td>{line.label}</td>
              <td>{formatPrice(line.cents)}</td>
            </tr>
          ))}
          <tr className="price-details__subtotal">
            <td>Prix d'un produit personnalisé</td>
            <td>{formatPrice(unitPrice)}</td>
          </tr>
          <tr className="price-details__total">
            <td>
              Total pour {choice.quantity} produit{plural} identique{plural}
            </td>
            <td>{formatPrice(unitPrice * choice.quantity)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
