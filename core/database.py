"""Database configuration and session management for Topic Hub."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session
from .models import Base

# SQLite performance optimizations
SQLITE_PRAGMAS = [
    "PRAGMA journal_mode=WAL",
    "PRAGMA synchronous=NORMAL",
    "PRAGMA cache_size=-64000",
    "PRAGMA foreign_keys=ON",
    "PRAGMA temp_store=memory",
    "PRAGMA mmap_size=30000000000",
]


def init_engine(db_path: str = "data/topic_hub.db"):
    """Initialize SQLAlchemy engine with SQLite optimizations.

    Args:
        db_path: Path to the SQLite database file

    Returns:
        SQLAlchemy Engine instance
    """
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        echo=False
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        """Apply SQLite pragmas on each connection."""
        cursor = dbapi_conn.cursor()
        for pragma in SQLITE_PRAGMAS:
            cursor.execute(pragma)
        cursor.close()

    return engine


def init_db(engine):
    """Create all tables in the database.

    Args:
        engine: SQLAlchemy Engine instance
    """
    Base.metadata.create_all(bind=engine)


# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False)


def get_session(engine):
    """Get a new session bound to the given engine.

    Args:
        engine: SQLAlchemy Engine instance

    Returns:
        New SQLAlchemy Session instance
    """
    return SessionLocal(bind=engine)
