// Étape 2 : la recette d'origine. Seuls les ingrédients "removable" peuvent être retirés.
import { formatPortion } from "../../pricing";
import type { Ingredient } from "../../types/product";

type IngredientsStepProps = {
  ingredients: Ingredient[];
  removedIds: string[];
  onChange: (removedIds: string[]) => void;
};

export default function IngredientsStep({ ingredients, removedIds, onChange }: IngredientsStepProps) {
  function toggle(id: string) {
    onChange(removedIds.includes(id) ? removedIds.filter((removed) => removed !== id) : [...removedIds, id]);
  }

  return (
    <section>
      <h2>Retirer des ingrédients</h2>
      <p className="step-hint">Décochez ce que vous ne voulez pas. Retirer un ingrédient ne change pas le prix.</p>

      <ul className="choice-list">
        {ingredients.map((ingredient) => {
          const kept = !removedIds.includes(ingredient.id);
          return (
            <li key={ingredient.id} className={kept ? "choice-row" : "choice-row choice-row--removed"}>
              <label className="choice-row__label">
                <input
                  type="checkbox"
                  checked={kept}
                  disabled={!ingredient.removable}
                  onChange={() => toggle(ingredient.id)}
                />
                <span>
                  <strong>{ingredient.name}</strong>
                  <small>{formatPortion(ingredient.quantity, ingredient.unit)}</small>
                </span>
              </label>
              {!ingredient.removable && <span className="badge">Indispensable</span>}
              {!kept && <span className="badge badge--removed">Retiré</span>}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
