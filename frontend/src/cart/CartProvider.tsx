// Fournit la commande en cours à toute l'application.
// Elle est sauvegardée dans le localStorage : un rechargement de la page ne la perd pas.

import { useEffect, useState, type ReactNode } from "react";
import { CartContext, type CartContextValue } from "./cartContext";
import type { CartItem } from "./cartTypes";

const STORAGE_KEY = "foodrush-cart";

function loadCart(): CartItem[] {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "[]");
  } catch {
    return [];
  }
}

export default function CartProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<CartItem[]>(loadCart);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  }, [items]);

  const value: CartContextValue = {
    items,
    addItem: (details, choice) => setItems((current) => [...current, { id: crypto.randomUUID(), details, choice }]),
    updateItem: (id, details, choice) =>
      setItems((current) => current.map((item) => (item.id === id ? { id, details, choice } : item))),
    removeItem: (id) => setItems((current) => current.filter((item) => item.id !== id)),
    clear: () => setItems([]),
  };

  return <CartContext value={value}>{children}</CartContext>;
}
