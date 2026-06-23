import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./shipping_portal.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def migrate_schema() -> None:
    """Apply lightweight schema fixes for dev SQLite databases."""
    inspector = inspect(engine)
    if not inspector.has_table("pdf_documents"):
        return

    columns = {col["name"] for col in inspector.get_columns("pdf_documents")}
    if "created_at" in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE pdf_documents DROP COLUMN created_at"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
