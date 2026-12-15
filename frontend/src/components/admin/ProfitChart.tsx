// Histogramme vertical groupé : pour chaque produit, trois barres côte à côte
// (ventes, dépenses, bénéfice). Dessiné en SVG, sans bibliothèque de graphiques.
//
// Accessibilité : légende, infobulle au survol ET au clavier (Tab), et le
// tableau des mêmes valeurs juste en dessous (aucune valeur n'est réservée au survol).

import { useState } from "react";
import { formatMargin, formatPrice } from "../../pricing";
import type { ProductStats } from "../../types/admin";

type Amount = "revenueCents" | "costCents" | "profitCents";

const SERIES: { key: Amount; label: string; short: string; className: string }[] = [
  { key: "revenueCents", label: "Ventes (chiffre d'affaires)", short: "ventes", className: "series-revenue" },
  { key: "costCents", label: "Dépenses (ingrédients)", short: "dépenses", className: "series-cost" },
  { key: "profitCents", label: "Bénéfice", short: "bénéfice", className: "series-profit" },
];

const TOP = 12; // marge au-dessus de la plus haute barre
const PLOT_HEIGHT = 260;
const AXIS_WIDTH = 64; // graduations à gauche
const LABEL_BAND = 130; // noms des produits, inclinés, sous l'axe
const BAR_GAP = 2; // espace entre deux barres d'un même produit
const CORNER = 4; // arrondi du bout de la barre

const axisFormatter = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });

// Pas "rond" des graduations (1, 2 ou 5 × 10^n centimes), pour 4 intervalles environ.
function niceStep(range: number): number {
  const rough = range / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const fraction = rough / power;
  return (fraction <= 1 ? 1 : fraction <= 2 ? 2 : fraction <= 5 ? 5 : 10) * power;
}

// Barre partant de la ligne du zéro (y0), arrondie seulement au bout (y1).
function barPath(x: number, width: number, y0: number, y1: number): string {
  const r = Math.min(CORNER, Math.abs(y1 - y0), width / 2);
  if (y1 <= y0) {
    // valeur positive : la barre monte
    return `M${x},${y0} V${y1 + r} A${r},${r} 0 0 1 ${x + r},${y1} H${x + width - r} A${r},${r} 0 0 1 ${x + width},${y1 + r} V${y0} Z`;
  }
  // valeur négative (perte) : la barre descend sous le zéro
  return `M${x},${y0} V${y1 - r} A${r},${r} 0 0 0 ${x + r},${y1} H${x + width - r} A${r},${r} 0 0 0 ${x + width},${y1 - r} V${y0} Z`;
}

// L'infobulle s'ouvre à droite du produit survolé, ou à sa gauche près du bord droit :
// elle ne cache jamais ses barres et ne sort pas du graphique.
const TOOLTIP_WIDTH = 240;
function tooltipLeft(x: number, groupWidth: number, chartWidth: number): number {
  if (x + groupWidth + TOOLTIP_WIDTH <= chartWidth) return x + groupWidth;
  return Math.max(0, x - TOOLTIP_WIDTH);
}

export default function ProfitChart({ products }: { products: ProductStats[] }) {
  const [active, setActive] = useState<number | null>(null);

  const values = products.flatMap((p) => SERIES.map((s) => p[s.key]));
  const maxValue = Math.max(0, ...values);
  const minValue = Math.min(0, ...values);
  if (maxValue === 0 && minValue === 0) {
    return <p className="status-message">Aucune vente pour ces produits : les barres apparaîtront après le premier paiement.</p>;
  }

  const step = niceStep(maxValue - minValue);
  const top = Math.ceil(maxValue / step) * step;
  const bottom = Math.floor(minValue / step) * step;
  const y = (value: number) => TOP + ((top - value) / (top - bottom)) * PLOT_HEIGHT;
  const ticks = Array.from({ length: Math.round((top - bottom) / step) + 1 }, (_, i) => bottom + i * step);

  // Peu de produits (une catégorie) : groupes plus larges. Barres de 24 px au maximum.
  const groupWidth = products.length <= 6 ? 120 : 66;
  const barWidth = Math.min(24, Math.floor((groupWidth - 18 - 2 * BAR_GAP) / SERIES.length));
  const groupInner = SERIES.length * barWidth + (SERIES.length - 1) * BAR_GAP;
  const width = AXIS_WIDTH + products.length * groupWidth + 8;
  const height = TOP + PLOT_HEIGHT + LABEL_BAND;
  const groupX = (index: number) => AXIS_WIDTH + index * groupWidth;
  const activeProduct = active === null ? null : products[active];

  return (
    <div className="profit-chart">
      <ul className="chart-legend" aria-label="Légende">
        {SERIES.map((series) => (
          <li key={series.key}>
            <span className={`chart-legend__swatch ${series.className}`} aria-hidden="true" />
            {series.label}
          </li>
        ))}
      </ul>

      <div className="profit-chart__scroll">
        <div className="profit-chart__canvas" style={{ width }}>
          <svg width={width} height={height} role="group" aria-label="Ventes, dépenses et bénéfice par produit">
            {ticks.map((tick) => (
              <g key={tick}>
                <line
                  className={tick === 0 ? "chart-baseline" : "chart-grid"}
                  x1={AXIS_WIDTH}
                  x2={width}
                  y1={y(tick)}
                  y2={y(tick)}
                />
                <text className="chart-tick" x={AXIS_WIDTH - 8} y={y(tick)} dy="0.32em" textAnchor="end">
                  {axisFormatter.format(tick / 100)}
                </text>
              </g>
            ))}

            {products.map((product, index) => {
              const start = groupX(index) + (groupWidth - groupInner) / 2;
              const center = groupX(index) + groupWidth / 2;
              return (
                <g key={product.productId} className={active !== null && active !== index ? "chart-group--dimmed" : ""}>
                  {SERIES.map((series, s) =>
                    product[series.key] === 0 ? null : (
                      <path
                        key={series.key}
                        className={series.className}
                        d={barPath(start + s * (barWidth + BAR_GAP), barWidth, y(0), y(product[series.key]))}
                      />
                    ),
                  )}
                  <text
                    className="chart-label"
                    transform={`translate(${center}, ${TOP + PLOT_HEIGHT + 14}) rotate(-35)`}
                    textAnchor="end"
                  >
                    {product.name}
                  </text>
                  {/* Zone de survol : toute la hauteur du groupe, pas seulement les barres. */}
                  <rect
                    className="chart-hit"
                    x={groupX(index)}
                    y={TOP}
                    width={groupWidth}
                    height={PLOT_HEIGHT}
                    tabIndex={0}
                    aria-label={`${product.name} : ventes ${formatPrice(product.revenueCents)}, dépenses ${formatPrice(product.costCents)}, bénéfice ${formatPrice(product.profitCents)}, marge ${formatMargin(product)}`}
                    onPointerEnter={() => setActive(index)}
                    onPointerLeave={() => setActive(null)}
                    onFocus={() => setActive(index)}
                    onBlur={() => setActive(null)}
                  />
                </g>
              );
            })}
          </svg>

          {activeProduct && active !== null && (
            <div
              className="chart-tooltip"
              style={{ left: tooltipLeft(groupX(active), groupWidth, width), top: TOP }}
              aria-hidden="true"
            >
              <p className="chart-tooltip__title">{activeProduct.name}</p>
              {SERIES.map((series) => (
                <p key={series.key} className="chart-tooltip__row">
                  <span className={`chart-tooltip__key ${series.className}`} />
                  <strong>{formatPrice(activeProduct[series.key])}</strong> {series.short}
                </p>
              ))}
              <p className="chart-tooltip__row">
                <span className="chart-tooltip__key" />
                <strong>{formatMargin(activeProduct)}</strong> de marge · {activeProduct.soldQuantity} vendu(s)
              </p>
            </div>
          )}
        </div>
      </div>

      <details className="chart-table">
        <summary>Voir les données en tableau</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Produit</th>
              <th scope="col">Vendus</th>
              <th scope="col">Ventes</th>
              <th scope="col">Dépenses</th>
              <th scope="col">Bénéfice</th>
              <th scope="col">Marge</th>
            </tr>
          </thead>
          <tbody>
            {products.map((product) => (
              <tr key={product.productId}>
                <th scope="row">{product.name}</th>
                <td>{product.soldQuantity}</td>
                <td>{formatPrice(product.revenueCents)}</td>
                <td>{formatPrice(product.costCents)}</td>
                <td>{formatPrice(product.profitCents)}</td>
                <td>{formatMargin(product)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
