"""
Point d'entrée du Catalog Service.

FastAPI "héberge" le service :
  - au démarrage : création des tables, données de démonstration, lancement du serveur gRPC ;
  - à l'arrêt : arrêt propre du serveur gRPC ;
  - une seule route HTTP, /health, pour vérifier que le processus est vivant
    (utile pour Docker et, plus tard, pour Kubernetes).

Toutes les fonctionnalités du catalogue passent par gRPC (port 50051), pas par REST.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.grpc_server import create_grpc_server
from app.seed import init_database

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")

GRPC_PORT = int(os.getenv("GRPC_PORT", "50051"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    grpc_server = create_grpc_server(GRPC_PORT)
    grpc_server.start()
    logging.getLogger("catalog").info("Serveur gRPC démarré sur le port %d", GRPC_PORT)

    yield  # --- l'application tourne ---

    grpc_server.stop(grace=2)


app = FastAPI(title="FoodRush - Catalog Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "grpc_port": GRPC_PORT}
