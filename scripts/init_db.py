"""Local database initialization and seeding CLI script."""

from datasphere.core.config import get_settings
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager


def main() -> None:
    """Create tables and seed default enterprise tenant, users, and warehouse facts."""
    settings = get_settings()
    settings.ensure_directories()
    db = DatabaseManager(settings)
    db.create_all()
    with db.session_scope() as session:
        result = seed_database(session)
    print(f"DataSphere DB initialized: {result}")


if __name__ == "__main__":
    main()
