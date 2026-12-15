"""
Point d'entrée de l'Admin Service (même organisation que les autres services).

FastAPI "héberge" le service :
  - au démarrage : migrations du schéma, coûts de démonstration manquants,
    serveur gRPC, consommation des événements "order.paid" (voir events.py) ;
  - à l'arrêt : arrêt propre de l'ensemble ;
  - une seule route HTTP, /health, pour vérifier que le processus est vivant.

Les statistiques passent uniquement par gRPC (port 50054), pas par REST.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.clients import CatalogClient, OrderClient
from app.database import upgrade_schema
from app.event_bus import connect
from app.events import create_consumer
from app.grpc_server import create_grpc_server
from app.seed import init_costs

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")

GRPC_PORT = int(os.getenv("GRPC_PORT", "50054"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    upgrade_schema()
    init_costs()
    grpc_server = create_grpc_server(GRPC_PORT, CatalogClient())
    grpc_server.start()
    logging.getLogger("admin").info("Serveur gRPC démarré sur le port %d", GRPC_PORT)
    consumer = create_consumer(connect(), OrderClient())
    consumer.start()

    yield  # --- l'application tourne ---

    consumer.stop()
    grpc_server.stop(grace=2)
    consumer.join(timeout=5)


app = FastAPI(title="FoodRush - Admin Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "grpc_port": GRPC_PORT}
