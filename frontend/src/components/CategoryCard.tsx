import { Link } from "react-router";
import type { CategoryDisplay } from "../categories";
import FoodImage from "./FoodImage";

export default function CategoryCard({ display }: { display: CategoryDisplay }) {
  return (
    <Link className="category-card" to={`/categories/${display.slug}`}>
      <FoodImage className="category-card__image" src={display.imageUrl} alt="" />
      <div className="category-card__content">
        <h2>{display.label}</h2>
        <p>{display.tagline}</p>
        <span className="category-card__cta">Voir les produits →</span>
      </div>
    </Link>
  );
}
