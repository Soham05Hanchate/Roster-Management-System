"""Clear DATASTRAW collections only when explicitly confirmed by the operator."""

import argparse

from app.core.constants import ENTITY_COLLECTIONS
from app.database.connection import get_database


def reset_database(confirm: bool = False) -> None:
    if not confirm:
        raise SystemExit("Database reset is destructive. Re-run with --confirm to delete roster data.")
    database = get_database()
    for collection in set(ENTITY_COLLECTIONS.values()):
        database[collection].delete_many({})
    print("All DATASTRAW roster collections were cleared.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", action="store_true", help="confirm deletion of all app collections")
    reset_database(parser.parse_args().confirm)
