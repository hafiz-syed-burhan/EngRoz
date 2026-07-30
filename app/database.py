"""
database.py
------------
Central SQLAlchemy engine, session factory and declarative base for
the EngRoz application. Every model in models.py inherits from the
`Base` declared here, and every request obtains a scoped session
through the `get_db` dependency defined at the bottom of this file.

The app defaults to a local SQLite file so it runs with zero external
setup on a fresh Ubuntu machine, but the connection string is read
from the DATABASE_URL environment variable so the same image can be
pointed at Postgres/MySQL in a production docker-compose stack
without changing a single line of code.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/engroz.db")

# SQLite needs this flag because, by default, it only allows the
# thread that created the connection to use it. FastAPI's dependency
# system can hand a session to a different thread pool worker, so we
# relax that restriction here.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False, future=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a database session per request
    and guarantees it is closed afterwards, even if the request
    handler raises an exception."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create the data directory (for the SQLite file) and all tables
    that do not already exist. Called once on application startup."""
    os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(bind=engine)
