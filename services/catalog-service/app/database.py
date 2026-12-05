"""
Connexion à PostgreSQL avec SQLAlchemy, et évolution du schéma avec Alembic.

Les informations de connexion viennent des variables d'environnement
(fournies par Docker Compose à partir du fichier infrastructure/.env).
Aucun mot de passe n'est écrit dans le code.
"""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def build_database_url() -> str:
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    database = os.environ["POSTGRES_DB"]
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{database}"


# L'engine gère les connexions vers PostgreSQL (une seule instance pour tout le service).
engine = create_engine(build_database_url(), pool_pre_ping=True)

# SessionLocal() ouvre une "session" : une conversation avec la base,
# utilisée le temps d'une requête puis refermée.
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Classe mère de toutes les tables SQLAlchemy (voir models.py)."""


SERVICE_DIR = Path(__file__).resolve().parent.parent


def upgrade_schema() -> None:
    """Applique les migrations Alembic manquantes (dossier migrations/versions).

    Alembic note dans la table "alembic_version" la dernière migration appliquée :
    une base existante n'exécute donc que les migrations plus récentes, sans
    perdre ses données.
    """
    config = Config(str(SERVICE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_DIR / "migrations"))

    tables = inspect(engine).get_table_names()
    if "products" in tables and "alembic_version" not in tables:
        # Base créée par la première version du service (avant Alembic) :
        # son schéma correspond exactement à la migration 0001.
        command.stamp(config, "0001")
    command.upgrade(config, "head")
