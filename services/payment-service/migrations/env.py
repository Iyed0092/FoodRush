"""Script lancé par Alembic pour appliquer les migrations sur la base PostgreSQL de l'Payment Service."""

from alembic import context

from app import models  # noqa: F401  (enregistre toutes les tables dans Base.metadata)
from app.database import Base, engine

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,  # utilisé par "alembic revision --autogenerate"
        transaction_per_migration=True,  # chaque migration est validée (COMMIT) séparément
    )
    with context.begin_transaction():
        context.run_migrations()
