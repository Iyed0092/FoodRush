// Client gRPC-Web de l'Admin Service (via Envoy, comme les autres services).
//
// Les statistiques (ventes, dépenses, bénéfices) sont calculées et triées par le
// serveur ; la page ne fait que les afficher.

import { GrpcWebFetchTransport } from "@protobuf-ts/grpcweb-transport";
import { useEffect, useState } from "react";
import { AdminServiceClient } from "../generated/admin.client";
import type { ProductSort, ProductStats, SalesTotals } from "../types/admin";
import type { Category } from "../types/product";
import { ENVOY_URL } from "./catalogApi";

const client = new AdminServiceClient(new GrpcWebFetchTransport({ baseUrl: ENVOY_URL }));

export type ProductStatsResult = { products: ProductStats[]; totals: SalesTotals };

export async function listProductStats(category: Category, sort: ProductSort): Promise<ProductStatsResult> {
  const { response } = await client.listProductStats({ category, sort });
  if (!response.totals) throw new Error("Réponse de l'Admin Service incomplète.");
  return { products: response.products, totals: response.totals };
}

// Charge les statistiques et les recharge quand le filtre, le tri ou `refresh` change.
// Pendant un rechargement, `data` garde la réponse précédente (pas de saut de mise en page)
// et `loading` vaut true.
export function useProductStats(category: Category, sort: ProductSort, refresh: number) {
  const key = `${category}/${sort}/${refresh}`;
  // key = la requête à laquelle `data` ou `error` répond.
  const [result, setResult] = useState<{ key: string; data?: ProductStatsResult; error: string } | null>(null);

  useEffect(() => {
    let active = true;
    listProductStats(category, sort)
      .then((data) => {
        if (active) setResult({ key, data, error: "" });
      })
      .catch(() => {
        const error = "Statistiques indisponibles : un service FoodRush ne répond pas. Le backend (Docker) est-il démarré ?";
        if (active) setResult((previous) => ({ key, data: previous?.data, error }));
      });
    return () => {
      active = false;
    };
  }, [category, sort, key]);

  return {
    data: result?.data,
    loading: result?.key !== key,
    error: result?.key === key ? result.error : "",
  };
}
