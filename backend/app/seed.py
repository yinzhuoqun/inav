"""Database initialisation: default settings, administrator and demo data."""

from __future__ import annotations

import json
import logging
import random
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .defaults import DEFAULT_SETTINGS
from .models import Category, ClickLog, Link, Setting, User, VisitLog
from .security import hash_password

logger = logging.getLogger("inav.seed")


def ensure_settings(db: Session) -> None:
    existing = {row.key for row in db.scalars(select(Setting)).all()}
    changed = False
    for key, value in DEFAULT_SETTINGS.items():
        if key not in existing:
            db.add(Setting(key=key, value=value))
            changed = True
    if changed:
        db.commit()


def ensure_admin(db: Session) -> None:
    username = str(settings.admin.get("username", "admin")).strip() or "admin"
    user = db.scalar(select(User).where(User.username == username))
    if user:
        if user.role != "admin":
            user.role = "admin"
            db.commit()
        return
    user = User(
        username=username,
        password_hash=hash_password(str(settings.admin.get("password", "admin"))),
        nickname=str(settings.admin.get("nickname", "管理员")),
        email=str(settings.admin.get("email", "")),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    logger.info("Created administrator account '%s'", username)


def _load_demo() -> dict:
    path = Path(settings.project_root) / "data" / "seed" / "demo_data.json"
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def seed_demo_data(db: Session) -> None:
    if not settings.seed_demo:
        return
    if (db.scalar(select(func.count(Category.id))) or 0) > 0:
        return
    if (db.scalar(select(func.count(Link.id))) or 0) > 0:
        return

    data = _load_demo()
    now = datetime.now()
    key_to_category: dict[str, Category] = {}

    for item in data.get("categories", []):
        category = Category(
            name=item["name"],
            icon=item.get("icon", "fa fa-folder"),
            description=item.get("description", ""),
            weight=int(item.get("weight", 0)),
            is_private=bool(item.get("is_private", False)),
            created_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=30),
        )
        db.add(category)
        db.flush()
        key_to_category[item["key"]] = category

    for item in data.get("categories", []):
        parent_key = item.get("parent_key")
        if parent_key and parent_key in key_to_category:
            category = key_to_category[item["key"]]
            category.parent_id = key_to_category[parent_key].id

    rng = random.Random(20260714)
    links: list[Link] = []
    for index, item in enumerate(data.get("links", [])):
        category = key_to_category.get(item["category_key"])
        if not category:
            continue
        created = now - timedelta(days=rng.randint(0, 24), hours=rng.randint(0, 23))
        link = Link(
            category_id=category.id,
            title=item["title"],
            url=item["url"],
            standby_url=item.get("standby_url", ""),
            icon=item.get("icon", ""),
            description=item.get("description", ""),
            weight=int(item.get("weight", 0)),
            is_private=bool(item.get("is_private", category.is_private)),
            is_top=bool(item.get("is_top", False)),
            created_at=created,
            updated_at=created,
        )
        db.add(link)
        links.append(link)
    db.flush()

    # A little synthetic activity so the dashboard looks alive on first run.
    for link in links:
        if rng.random() < 0.75:
            link.clicks = rng.randint(1, 90)
    db.flush()

    for day_offset in range(6, -1, -1):
        day = now - timedelta(days=day_offset)
        for _ in range(rng.randint(6, 16)):
            db.add(
                VisitLog(
                    ip=f"127.0.0.1",
                    user_agent="seed",
                    path="/",
                    created_at=day.replace(
                        hour=rng.randint(8, 22), minute=rng.randint(0, 59)
                    ),
                )
            )
        for _ in range(rng.randint(4, 12)):
            link = rng.choice(links)
            db.add(
                ClickLog(
                    link_id=link.id,
                    ip="127.0.0.1",
                    user_agent="seed",
                    created_at=day.replace(
                        hour=rng.randint(8, 22), minute=rng.randint(0, 59)
                    ),
                )
            )

    db.commit()
    logger.info("Imported demo data: %s categories, %s links", len(key_to_category), len(links))


def seed_database(db: Session) -> None:
    ensure_settings(db)
    ensure_admin(db)
    seed_demo_data(db)
