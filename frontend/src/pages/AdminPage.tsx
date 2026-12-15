// Espace administration : deux vues, chacune avec sa propre adresse.
//   /admin              les produits et le nombre d'unités vendues, triables ;
//   /admin/rentabilite  ventes, dépenses et bénéfice par produit (histogramme).
// Toutes les données viennent de l'Admin Service (gRPC-Web, via Envoy).

import { useState } from "react";
import { NavLink } from "react-router";
import ProfitChart from "../components/admin/ProfitChart";
import SoldProductCard from "../components/admin/SoldProductCard";
import StatTiles from "../components/admin/StatTiles";
import { CATEGORY_DISPLAYS } from "../categories";
import { formatMargin, formatPrice } from "../pricing";
import { useProductStats } from "../services/adminApi";
import { ProductSort } from "../types/admin";
import { Category } from "../types/product";

const PRODUCT_SORTS = [
  { value: ProductSort.MOST_SOLD, label: "Les plus vendus" },
  { value: ProductSort.NAME, label: "Ordre alphabétique" },
  { value: ProductSort.PRICE_DESC, label: "Les plus chers" },
  { value: ProductSort.PRICE_ASC, label: "Les moins chers" },
];

const PROFIT_SORTS = [
  { value: ProductSort.MOST_PROFIT, label: "Bénéfice" },
  { value: ProductSort.MOST_REVENUE, label: "Ventes (chiffre d'affaires)" },
  { value: ProductSort.BEST_MARGIN, label: "Marge en %" },
];

export default function AdminPage({ view }: { view: "products" | "profit" }) {
  const [refresh, setRefresh] = useState(0);

  return (
    <main className="container">
      <section className="page-header admin-header">
        <div>
          <p className="eyebrow">Espace administration</p>
          <h1>{view === "products" ? "Produits vendus" : "Ventes et bénéfices"}</h1>
          <p>Seules les commandes payées sont comptées comme des ventes.</p>
        </div>
        <button type="button" className="btn btn--ghost" onClick={() => setRefresh((n) => n + 1)}>
          Actualiser
        </button>
      </section>

      <nav className="admin-tabs" aria-label="Vues de l'administration">
        <NavLink to="/admin" end>
          Produits vendus
        </NavLink>
        <NavLink to="/admin/rentabilite">Ventes et bénéfices</NavLink>
      </nav>

      {view === "products" ? <ProductsView refresh={refresh} /> : <ProfitView refresh={refresh} />}
    </main>
  );
}

function SortSelect({ value, options, onChange }: {
  value: ProductSort;
  options: { value: ProductSort; label: string }[];
  onChange: (sort: ProductSort) => void;
}) {
  return (
    <label className="filter-field">
      Trier par
      <select value={value} onChange={(event) => onChange(Number(event.target.value))}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function ProductsView({ refresh }: { refresh: number }) {
  const [sort, setSort] = useState(ProductSort.MOST_SOLD);
  const { data, loading, error } = useProductStats(Category.CATEGORY_UNSPECIFIED, sort, refresh);

  return (
    <>
      <div className="filter-row">
        <SortSelect value={sort} options={PRODUCT_SORTS} onChange={setSort} />
      </div>

      {error && <p className="status-message status-message--error">{error}</p>}

      {data && (
        <div className={loading ? "admin-content admin-content--loading" : "admin-content"}>
          <StatTiles
            tiles={[
              { label: "Commandes payées", value: String(data.totals.paidOrders) },
              { label: "Produits vendus", value: String(data.totals.soldQuantity) },
              { label: "Chiffre d'affaires", value: formatPrice(data.totals.revenueCents) },
            ]}
          />
          <div className="product-grid">
            {data.products.map((product) => (
              <SoldProductCard key={product.productId} product={product} />
            ))}
          </div>
        </div>
      )}

      {!data && !error && (
        <div className="product-grid">
          {[1, 2, 3].map((n) => (
            <div key={n} className="product-card skeleton" />
          ))}
        </div>
      )}
    </>
  );
}

function ProfitView({ refresh }: { refresh: number }) {
  const [category, setCategory] = useState(Category.CATEGORY_UNSPECIFIED);
  const [sort, setSort] = useState(ProductSort.MOST_PROFIT);
  const { data, loading, error } = useProductStats(category, sort, refresh);

  return (
    <>
      <div className="filter-row">
        <label className="filter-field">
          Produits
          <select value={category} onChange={(event) => setCategory(Number(event.target.value))}>
            <option value={Category.CATEGORY_UNSPECIFIED}>Toute la carte</option>
            {CATEGORY_DISPLAYS.map((display) => (
              <option key={display.category} value={display.category}>
                {display.label}
              </option>
            ))}
          </select>
        </label>
        <SortSelect value={sort} options={PROFIT_SORTS} onChange={setSort} />
      </div>

      {error && <p className="status-message status-message--error">{error}</p>}

      {data && (
        <div className={loading ? "admin-content admin-content--loading" : "admin-content"}>
          <StatTiles
            tiles={[
              { label: "Ventes (chiffre d'affaires)", value: formatPrice(data.totals.revenueCents) },
              { label: "Dépenses (ingrédients)", value: formatPrice(data.totals.costCents) },
              { label: "Bénéfice", value: formatPrice(data.totals.profitCents) },
              { label: "Marge", value: formatMargin(data.totals) },
            ]}
          />
          <section className="chart-card">
            <ProfitChart products={data.products} />
          </section>
          <p className="step-hint">
            Ventes : ce que les clients ont payé pour chaque produit, extras, sauces et boisson compris. Dépenses :
            coût des ingrédients au moment de la vente.
          </p>
        </div>
      )}

      {!data && !error && <div className="chart-card skeleton" />}
    </>
  );
}
