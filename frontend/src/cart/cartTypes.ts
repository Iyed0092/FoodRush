// Forme des données de la commande en cours, côté navigateur.
import type { OrderItemRequest } from "../types/order";
import type { ProductDetails } from "../types/product";

// Les choix du client pour UN produit personnalisé.
export type Customization = {
  quantity: number; // nombre de produits identiques
  removedIngredientIds: string[];
  extras: Record<string, number>; // identifiant de l'extra -> portions par produit
  sauces: Record<string, number>; // identifiant de la sauce -> portions par produit
  beverage: { id: string; quantity: number } | null;
};

export const EMPTY_CUSTOMIZATION: Customization = {
  quantity: 1,
  removedIngredientIds: [],
  extras: {},
  sauces: {},
  beverage: null,
};

// Une ligne du panier : les choix + les données du Catalogue (noms, prix affichés).
export type CartItem = {
  id: string;
  details: ProductDetails;
  choice: Customization;
};

// Ce que l'on envoie à l'Order Service : des identifiants et des quantités, aucun prix.
export function toOrderItemRequest({ details, choice }: CartItem): OrderItemRequest {
  const toChoices = (selected: Record<string, number>) =>
    Object.entries(selected).map(([id, quantity]) => ({ id, quantity }));

  return {
    baseProductId: details.product.id,
    quantity: choice.quantity,
    removedIngredientIds: choice.removedIngredientIds,
    extras: toChoices(choice.extras),
    sauces: toChoices(choice.sauces),
    beverage: choice.beverage ?? undefined,
  };
}
