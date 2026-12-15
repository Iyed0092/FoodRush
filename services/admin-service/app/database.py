"""
Connexion à la base PostgreSQL de l'Admin Service, et évolution du schéma avec Alembic.

Cette base est PROPRE à l'Admin Service : il n'accède jamais aux bases du
Catalogue ni des commandes. Il interroge ces services en gRPC et reçoit les
paiements par événements Redis. Les informations de connexion viennent des
variables d'environnement fournies par Docker Compose (ou Kubernetes).
"""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def build_database_url() -> str:
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    database = os.environ["POSTGRES_DB"]
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{database}"


# hide_parameters : les valeurs envoyées à PostgreSQL n'apparaissent pas dans les erreurs journalisées.
engine = create_engine(build_database_url(), pool_pre_ping=True, hide_parameters=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Classe mère de toutes les tables SQLAlchemy (voir models.py)."""


SERVICE_DIR = Path(__file__).resolve().parent.parent


def upgrade_schema() -> None:
    """Applique les migrations Alembic manquantes (dossier migrations/versions)."""
    config = Config(str(SERVICE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_DIR / "migrations"))
    command.upgrade(config, "head")
