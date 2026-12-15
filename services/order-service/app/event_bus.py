"""
Bus d'événements : Redis Streams.

Ce fichier ne connaît pas le métier. Il est identique dans l'Order, le Payment et
l'Admin Service (chaque microservice reste autonome, sans bibliothèque partagée).

Pourquoi Streams et pas Pub/Sub ? Pub/Sub oublie un message si personne n'écoute.
Un stream le CONSERVE, et un "consumer group" retient ce qui a été traité :
  XADD        publie un événement ;
  XREADGROUP  lit les événements jamais distribués au groupe ;
  XACK        confirme le traitement (sinon l'événement reste "en attente") ;
  XAUTOCLAIM  reprend un événement laissé en attente (service arrêté, base en panne...).

Un événement est donc livré AU MOINS une fois : les traitements doivent être idempotents.
"""

import logging
import os
import socket
import threading
from collections.abc import Callable

import redis

logger = logging.getLogger("events")

STREAM_MAX_LENGTH = 10_000  # les plus vieux événements sont effacés au-delà (environ)
DEAD_LETTER_STREAM = "events.dead-letter"  # événements illisibles, gardés pour analyse
BLOCK_MS = 2_000  # attente maximale d'un nouvel événement
RETRY_AFTER_MS = 10_000  # délai avant de reprendre un événement non confirmé
RECONNECT_SECONDS = 2


class InvalidEventError(Exception):
    """Événement illisible : réessayer ne servirait à rien."""


def connect() -> redis.Redis:
    """Aucune connexion n'est ouverte ici : le service démarre même si Redis est arrêté."""
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        password=os.getenv("REDIS_PASSWORD") or None,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=10,  # doit rester supérieur à BLOCK_MS
    )


def publish(client: redis.Redis, stream: str, event: dict[str, str]) -> None:
    client.xadd(stream, event, maxlen=STREAM_MAX_LENGTH, approximate=True)


class StreamConsumer(threading.Thread):
    """Lit un stream en arrière-plan et confie chaque événement à `handler`.

    handler réussit                 -> XACK
    handler lève InvalidEventError  -> copie dans DEAD_LETTER_STREAM, puis XACK
    handler lève une autre erreur   -> pas de XACK : nouvel essai après RETRY_AFTER_MS
    """

    def __init__(
        self,
        client: redis.Redis,
        stream: str,
        group: str,
        handler: Callable[[dict[str, str]], None],
        retry_after_ms: int = RETRY_AFTER_MS,
    ):
        super().__init__(name=f"consumer-{stream}", daemon=True)
        self.client = client
        self.stream = stream
        self.group = group
        self.handler = handler
        self.retry_after_ms = retry_after_ms
        self.consumer = socket.gethostname()  # nom du conteneur ou du pod
        self.stopping = threading.Event()

    def run(self) -> None:
        while not self.stopping.is_set():
            try:
                self.create_group()
                while not self.stopping.is_set():
                    self.poll()
            except redis.RedisError as error:
                logger.warning("Redis indisponible (%s), nouvel essai dans %d s", error, RECONNECT_SECONDS)
                self.stopping.wait(RECONNECT_SECONDS)

    def stop(self) -> None:
        self.stopping.set()

    def create_group(self) -> None:
        """id="0" : le groupe lit le stream depuis le début, y compris ce qui a été
        publié avant son premier démarrage."""
        try:
            self.client.xgroup_create(self.stream, self.group, id="0", mkstream=True)
        except redis.ResponseError as error:
            if "BUSYGROUP" not in str(error):  # BUSYGROUP = le groupe existe déjà
                raise

    def poll(self, block_ms: int = BLOCK_MS) -> None:
        """Un tour de boucle : d'abord les événements abandonnés, puis un nouveau."""
        abandoned = self.client.xautoclaim(
            self.stream, self.group, self.consumer, min_idle_time=self.retry_after_ms, start_id="0-0", count=10
        )[1]
        for message_id, event in abandoned:
            self.process(message_id, event)

        # ">" = jamais distribué. count=1 : un événement n'attend pas derrière un traitement lent.
        for _, messages in self.client.xreadgroup(
            self.group, self.consumer, {self.stream: ">"}, count=1, block=block_ms
        ) or []:
            for message_id, event in messages:
                self.process(message_id, event)

    def process(self, message_id: str, event: dict[str, str]) -> None:
        try:
            self.handler(event)
        except InvalidEventError as error:
            logger.error("Événement %s illisible, mis de côté : %s", message_id, error)
            publish(self.client, DEAD_LETTER_STREAM, {"source": f"{self.stream}/{message_id}", "event": str(event)})
        except Exception:
            logger.exception("Échec du traitement de l'événement %s, il sera repris", message_id)
            return
        self.client.xack(self.stream, self.group, message_id)
