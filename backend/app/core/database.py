from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

connect_args = (
    {"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {}
)
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    # Ensure ORM models are imported before creating tables.
    from sqlalchemy import text
    from .. import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Lightweight additive column migration for existing SQLite databases.
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as conn:
            cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(documents)")).fetchall()
            }
            if "content_hash" not in cols:
                conn.execute(text("ALTER TABLE documents ADD COLUMN content_hash VARCHAR(64)"))
            if "source_type" not in cols:
                conn.execute(text("ALTER TABLE documents ADD COLUMN source_type VARCHAR(20) DEFAULT 'document'"))


def get_db():
    with SessionLocal() as session:
        yield session

