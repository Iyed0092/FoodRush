// Affichage et estimation des prix côté navigateur.
//
// Ce calcul sert UNIQUEMENT à l'affichage pendant la personnalisation.
// Le prix réellement facturé est recalculé par l'Order Service à partir
// des prix du Catalogue : le serveur ne fait jamais confiance au navigateur.

import type { Customization } from "./cart/cartTypes";
import type { CustomizationOption, ProductDetails } from "./types/product";

// Les prix arrivent en centimes (850) et s'affichent en euros ("8,50 €").
const priceFormatter = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" });

export function formatPrice(cents: number): string {
  return priceFormatter.format(cents / 100);
}

// Marge d'un produit : "72,6 %", ou "—" s'il n'a jamais été vendu.
export function formatMargin(product: { revenueCents: number; marginPercent: number }): string {
  if (product.revenueCents === 0) return "—";
  return `${product.marginPercent.toLocaleString("fr-FR", { maximumFractionDigits: 1 })} %`;
}

// "30 g", "330 ml", "1 pièce"
export function formatPortion(quantity: number, unit: string): string {
  if (unit === "piece") return `${quantity} pièce${quantity > 1 ? "s" : ""}`;
  return `${quantity} ${unit}`;
}

// Total des portions choisies : { cheddar: 2 } -> 2 × prix du cheddar.
function optionsTotal(selected: Record<string, number>, options: CustomizationOption[]): number {
  return options.reduce((total, option) => total + (selected[option.id] ?? 0) * option.priceCents, 0);
}

// Prix d'UN produit personnalisé = produit de base + extras + sauces + boisson
// (les ingrédients retirés ne changent pas le prix).
export function unitPriceCents(details: ProductDetails, choice: Customization): number {
  const beverage = details.beverages.find((option) => option.id === choice.beverage?.id);
  return (
    details.product.basePriceCents +
    optionsTotal(choice.extras, details.extras) +
    optionsTotal(choice.sauces, details.sauces) +
    (beverage && choice.beverage ? choice.beverage.quantity * beverage.priceCents : 0)
  );
}
