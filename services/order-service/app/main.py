"""
Point d'entrée de l'Order Service (même organisation que le Catalog Service).

FastAPI "héberge" le service :
  - au démarrage : migrations du schéma, serveur gRPC, publication et consommation
    des événements Redis (voir events.py) ;
  - à l'arrêt : arrêt propre de l'ensemble ;
  - une seule route HTTP, /health, pour vérifier que le processus est vivant.

Les commandes passent uniquement par gRPC (port 50052), pas par REST.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import upgrade_schema
from app.event_bus import connect
from app.events import OutboxPublisher, create_consumer
from app.grpc_server import create_grpc_server

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")

GRPC_PORT = int(os.getenv("GRPC_PORT", "50052"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    upgrade_schema()
    grpc_server = create_grpc_server(GRPC_PORT)
    grpc_server.start()
    logging.getLogger("order").info("Serveur gRPC démarré sur le port %d", GRPC_PORT)
    redis_client = connect()
    workers = [OutboxPublisher(redis_client), create_consumer(redis_client)]
    for worker in workers:
        worker.start()

    yield  # --- l'application tourne ---

    for worker in workers:
        worker.stop()
    grpc_server.stop(grace=2)
    for worker in workers:
        worker.join(timeout=5)


app = FastAPI(title="FoodRush - Order Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "grpc_port": GRPC_PORT}
