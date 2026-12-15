// Le protocole gRPC transporte le message d'erreur dans un en-tête HTTP, encodé
// en pourcentages ("é" devient "%C3%A9") : on le décode avant de l'afficher.
export function decodeGrpcMessage(message: string): string {
  try {
    return decodeURIComponent(message);
  } catch {
    return message;
  }
}
