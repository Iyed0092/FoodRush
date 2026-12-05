import { useEffect, useState } from "react";
import CategoryCard from "../components/CategoryCard";
import { findDisplayByCategory, type CategoryDisplay } from "../categories";
import { listCategories } from "../services/catalogApi";

export default function CategoriesPage() {
  // null = chargement en cours
  const [categories, setCategories] = useState<CategoryDisplay[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true; // évite de modifier l'état si la page a été quittée entre-temps

    listCategories()
      .then((list) => {
        if (active) setCategories(list.map(findDisplayByCategory).filter((display) => display !== undefined));
      })
      .catch(() => {
        if (active) setError("Impossible de contacter le Catalog Service. Le backend (Docker) est-il démarré ?");
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="container">
      <section className="hero">
        <span className="eyebrow">Burgers · Tacos · Pizzas · Bowls · Desserts</span>
        <h1>
          Bienvenue chez <span className="highlight">FoodRush</span>
        </h1>
        <p>Des recettes généreuses préparées à la minute. Choisissez une catégorie, puis composez votre produit : ingrédients, extras, sauces et boisson.</p>
      </section>

      {error && <p className="status-message status-message--error">{error}</p>}

      <div className="category-grid">
        {categories === null && !error && <p className="status-message">Chargement des catégories…</p>}
        {categories?.map((display) => (
          <CategoryCard key={display.slug} display={display} />
        ))}
      </div>
    </main>
  );
}
