import { Link } from "react-router";
import { formatPrice } from "../pricing";
import type { Product } from "../types/product";
import FoodImage from "./FoodImage";

// Toute la carte est un lien vers le parcours de personnalisation du produit.
export default function ProductCard({ product }: { product: Product }) {
  return (
    <Link className="product-card" to={`/produits/${product.id}`}>
      <FoodImage className="product-card__image" src={product.imageUrl} alt={product.name} />

      <div className="product-card__body">
        <div className="product-card__title">
          <h3>{product.name}</h3>
          <span className="price">{formatPrice(product.basePriceCents)}</span>
        </div>

        {product.description && <p className="product-card__description">{product.description}</p>}

        <ul className="ingredient-list" aria-label="Ingrédients">
          {product.ingredients.map((ingredient) => (
            <li key={ingredient.id}>{ingredient.name}</li>
          ))}
        </ul>

        <span className="product-card__cta">Personnaliser →</span>
      </div>
    </Link>
  );
}
