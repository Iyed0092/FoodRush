"""
Insère les coûts de démonstration MANQUANTS (même principe que le seed du Catalogue).

Un coût déjà présent n'est jamais modifié : si un gérant le corrige en base,
un redémarrage ne l'écrase pas.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cost_data import UNIT_COSTS
from app.database import SessionLocal
from app.models import UnitCostRow


def insert_missing_costs(session: Session) -> int:
    existing = set(session.execute(select(UnitCostRow.item_type, UnitCostRow.item_id)).tuples())
    added = 0
    for item_type, costs in UNIT_COSTS.items():
        for item_id, cost_cents in costs.items():
            if (item_type.value, item_id) not in existing:
                session.add(UnitCostRow(item_type=item_type.value, item_id=item_id, cost_cents=cost_cents))
                added += 1
    session.commit()
    return added


def init_costs() -> None:
    with SessionLocal() as session:
        insert_missing_costs(session)
