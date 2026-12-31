"""SQLAlchemy database engine and session configuration."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings


def _normalize_database_url(url: str) -> str:
    """Normalize ``DATABASE_URL`` for the installed psycopg v3 driver.

    Render (and some other providers) may emit ``postgres://`` or a plain
    ``postgresql://`` URL. SQLAlchemy needs the explicit
    ``postgresql+psycopg://`` scheme to use psycopg v3. SQLite URLs and any
    URL that already selects a driver are returned unchanged.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


engine = create_engine(_normalize_database_url(settings.DATABASE_URL), pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
