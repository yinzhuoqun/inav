"""Database engine, session factory and declarative base."""

from __future__ import annotations

import logging
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

logger = logging.getLogger("inav.database")


class Base(DeclarativeBase):
    pass


def _ensure_mysql_database() -> None:
    """Make sure the configured MySQL database exists.

    First try to open the target database directly (the common case, and the one
    that only requires privileges on that schema). Only create it when the server
    reports "unknown database" (MySQL error 1049).
    """
    cfg = settings.mysql
    import pymysql
    from pymysql.err import OperationalError

    name = str(cfg.get("database", "inav"))
    safe_name = name.replace("`", "``")
    base_kwargs = {
        "host": cfg.get("host", "127.0.0.1"),
        "port": int(cfg.get("port", 3306)),
        "user": cfg.get("user", "root"),
        "password": str(cfg.get("password", "")),
        "charset": str(cfg.get("charset", "utf8mb4")),
        "connect_timeout": 8,
    }

    try:
        conn = pymysql.connect(database=name, **base_kwargs)
    except OperationalError as exc:
        if not exc.args or exc.args[0] != 1049:
            raise
        logger.info("MySQL database '%s' does not exist, creating it", name)
        server = pymysql.connect(**base_kwargs)
        try:
            with server.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{safe_name}` "
                    "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            server.commit()
        finally:
            server.close()
    else:
        conn.close()
        logger.debug("MySQL database '%s' already exists", name)


def _build_engine():
    if settings.db_type == "mysql":
        _ensure_mysql_database()
        cfg = settings.mysql
        return create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_recycle=3600,
            pool_size=int(cfg.get("pool_size", 10)),
            max_overflow=int(cfg.get("max_overflow", 20)),
            echo=bool(settings.app.get("debug")),
        )

    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False, "timeout": 30},
        echo=bool(settings.app.get("debug")),
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    return engine


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def init_db() -> None:
    # Import models so that every table is registered on Base.metadata.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database schema ready (%s)", settings.db_type)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
