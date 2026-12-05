// Les types des données NE sont PAS réécrits à la main : ils sont générés
// depuis contracts/catalog.proto (commande : npm run proto) dans src/generated.
// On les ré-exporte ici pour que les composants n'importent pas directement le code généré.
import type { Beverage, Extra, Product, Sauce } from "../generated/catalog";

export type { Beverage, Extra, Ingredient, Product, Sauce } from "../generated/catalog";
export { Category } from "../generated/catalog";

// Réponse de GetProduct : un produit et les options que le client peut lui ajouter.
export type ProductDetails = {
  product: Product;
  sauces: Sauce[];
  extras: Extra[];
  beverages: Beverage[];
};

// Sauce, extra et boisson ont la même forme (portion standard + prix d'une portion).
export type CustomizationOption = Sauce | Extra | Beverage;
