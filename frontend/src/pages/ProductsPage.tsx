import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import ProductCard from "../components/ProductCard";
import { findDisplayBySlug } from "../categories";
import { listProductsByCategory } from "../services/catalogApi";
import type { Product } from "../types/product";

export default function ProductsPage() {
  const { category: slug } = useParams(); // "burger", "pizza"... (voir categories.ts)
  const display = findDisplayBySlug(slug);

  // null = chargement en cours
  const [products, setProducts] = useState<Product[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!display) return;
    let active = true;

    listProductsByCategory(display.category)
      .then((list) => {
        if (active) setProducts(list);
      })
      .catch(() => {
        if (active) setError("Impossible de charger les produits. Le backend (Docker) est-il démarré ?");
      });

    return () => {
      active = false;
    };
  }, [display]);

  return (
    <main className="container">
      <Link className="back-link" to="/">
        ← Toutes les catégories
      </Link>

      {!display ? (
        <p className="status-message status-message--error">Cette catégorie n'existe pas.</p>
      ) : (
        <>
          <section className="page-header">
            <h1>Nos {display.label}</h1>
            <p>{display.tagline}</p>
          </section>

          {error && <p className="status-message status-message--error">{error}</p>}

          <div className="product-grid">
            {products === null && !error && [1, 2, 3].map((n) => <div key={n} className="product-card skeleton" />)}
            {products?.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>

          {products?.length === 0 && <p className="status-message">Aucun produit pour le moment.</p>}
        </>
      )}
    </main>
  );
}
