// Commande en cours, partagée par toutes les pages (React Context).
// Le composant qui la fournit est CartProvider.tsx ; les pages la lisent avec useCart().

import { createContext, useContext } from "react";
import type { ProductDetails } from "../types/product";
import type { CartItem, Customization } from "./cartTypes";

export type CartContextValue = {
  items: CartItem[];
  addItem: (details: ProductDetails, choice: Customization) => void;
  updateItem: (id: string, details: ProductDetails, choice: Customization) => void;
  removeItem: (id: string) => void;
  clear: () => void;
};

export const CartContext = createContext<CartContextValue | null>(null);

export function useCart(): CartContextValue {
  const cart = useContext(CartContext);
  if (!cart) throw new Error("useCart doit être utilisé à l'intérieur de <CartProvider>.");
  return cart;
}
