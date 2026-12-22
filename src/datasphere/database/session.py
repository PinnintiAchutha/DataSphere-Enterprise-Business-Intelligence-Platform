"""Database engine, session factory, and transaction management."""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from datasphere.core.config import Settings, get_settings
from datasphere.database.base import Base


class DatabaseManager:
    """Manages SQLAlchemy engine, session lifecycle, and schema initialization."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        connect_args = (
            {"check_same_thread": False} if self._settings.is_sqlite else {}
        )
        engine_kwargs: dict[str, object] = {
            "echo": self._settings.db_echo,
            "future": True,
            "connect_args": connect_args,
        }
        if not self._settings.is_sqlite:
            engine_kwargs["pool_size"] = self._settings.db_pool_size
            engine_kwargs["max_overflow"] = self._settings.db_max_overflow

        self.engine: Engine = create_engine(
            self._settings.database_url, **engine_kwargs
        )
        if self._settings.is_sqlite:
            @event.listens_for(self.engine, "connect")
            def _enable_sqlite_fk(dbapi_connection: object, _record: object) -> None:
                cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )

    def create_all(self) -> None:
        """Create all registered ORM tables."""
        import datasphere.database.models  # noqa: F401

        Base.metadata.create_all(bind=self.engine)

    def drop_all(self) -> None:
        """Drop all registered ORM tables (used in testing)."""
        import datasphere.database.models  # noqa: F401

        Base.metadata.drop_all(bind=self.engine)

    def ping(self) -> bool:
        """Execute a lightweight connectivity check."""
        with self.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional database session scope."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


_default_db_manager: DatabaseManager | None = None


def get_db_manager(settings: Settings | None = None) -> DatabaseManager:
    """Return singleton DatabaseManager (or create with given settings)."""
    global _default_db_manager
    if settings is not None:
        return DatabaseManager(settings)
    if _default_db_manager is None:
        _default_db_manager = DatabaseManager()
    return _default_db_manager


def get_db_session() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    mgr = get_db_manager()
    session = mgr.SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
