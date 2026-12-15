import { findDisplayByCategory } from "../../categories";
import { formatPrice } from "../../pricing";
import type { ProductStats } from "../../types/admin";
import FoodImage from "../FoodImage";

// Même carte que le catalogue, avec en haut à gauche le nombre d'unités vendues.
export default function SoldProductCard({ product }: { product: ProductStats }) {
  return (
    <article className="product-card sold-card">
      <div className="sold-card__media">
        <FoodImage className="product-card__image" src={product.imageUrl} alt={product.name} />
        <span className="sold-badge">
          <strong>{product.soldQuantity}</strong> vendu{product.soldQuantity > 1 ? "s" : ""}
        </span>
      </div>

      <div className="product-card__body">
        <div className="product-card__title">
          <h3>{product.name}</h3>
          <span className="price">{formatPrice(product.basePriceCents)}</span>
        </div>
        <p className="sold-card__meta">
          {findDisplayByCategory(product.category)?.label ?? "Autre"} · Chiffre d'affaires :{" "}
          {formatPrice(product.revenueCents)}
        </p>
      </div>
    </article>
  );
}
