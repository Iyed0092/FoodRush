"""
Connexion à la base PostgreSQL de l'Order Service, et évolution du schéma avec Alembic.

Cette base est PROPRE à l'Order Service : il n'accède jamais à celle du
Catalogue (il lui parle uniquement en gRPC). Les informations de connexion
viennent des variables d'environnement fournies par Docker Compose.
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


engine = create_engine(build_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Classe mère de toutes les tables SQLAlchemy (voir models.py)."""


SERVICE_DIR = Path(__file__).resolve().parent.parent


def upgrade_schema() -> None:
    """Applique les migrations Alembic manquantes (dossier migrations/versions)."""
    config = Config(str(SERVICE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_DIR / "migrations"))
    command.upgrade(config, "head")
