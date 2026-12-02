"""Admin dashboard statistics."""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import require_admin
from ..models import Category, ClickLog, Link, User, VisitLog

router = APIRouter(prefix="/api/admin", tags=["admin-stats"])

APP_VERSION = "1.0.0"


def _count(db: Session, model) -> int:
    return int(db.scalar(select(func.count(model.id))) or 0)


@router.get("/stats/overview")
def overview(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = (today_start - timedelta(days=6))

    total_links = _count(db, Link)
    total_categories = _count(db, Category)
    total_users = _count(db, User)
    total_visits = _count(db, VisitLog)
    total_clicks = int(db.scalar(select(func.coalesce(func.sum(Link.clicks), 0))) or 0)
    private_links = int(
        db.scalar(select(func.count(Link.id)).where(Link.is_private.is_(True))) or 0
    )
    today_visits = int(
        db.scalar(
            select(func.count(VisitLog.id)).where(VisitLog.created_at >= today_start)
        )
        or 0
    )
    today_clicks = int(
        db.scalar(
            select(func.count(ClickLog.id)).where(ClickLog.created_at >= today_start)
        )
        or 0
    )

    buckets: dict[str, dict] = {}
    for offset in range(6, -1, -1):
        day = today_start - timedelta(days=offset)
        key = day.strftime("%Y-%m-%d")
        buckets[key] = {"date": key, "label": day.strftime("%m-%d"), "visits": 0, "clicks": 0}

    for created_at in db.scalars(
        select(VisitLog.created_at).where(VisitLog.created_at >= week_start)
    ).all():
        key = created_at.strftime("%Y-%m-%d")
        if key in buckets:
            buckets[key]["visits"] += 1

    for created_at in db.scalars(
        select(ClickLog.created_at).where(ClickLog.created_at >= week_start)
    ).all():
        key = created_at.strftime("%Y-%m-%d")
        if key in buckets:
            buckets[key]["clicks"] += 1

    top_rows = db.execute(
        select(Link, Category.name)
        .join(Category, Category.id == Link.category_id, isouter=True)
        .order_by(Link.clicks.desc(), Link.id.asc())
        .limit(8)
    ).all()
    top_links = [
        {
            "id": link.id,
            "title": link.title,
            "url": link.url,
            "clicks": link.clicks,
            "category_name": category_name or "未分类",
            "is_private": link.is_private,
        }
        for link, category_name in top_rows
    ]

    recent_rows = db.execute(
        select(Link, Category.name)
        .join(Category, Category.id == Link.category_id, isouter=True)
        .order_by(Link.created_at.desc(), Link.id.desc())
        .limit(8)
    ).all()
    recent_links = [
        {
            "id": link.id,
            "title": link.title,
            "url": link.url,
            "created_at": link.created_at.isoformat() if link.created_at else None,
            "category_name": category_name or "未分类",
            "clicks": link.clicks,
        }
        for link, category_name in recent_rows
    ]

    distribution_rows = db.execute(
        select(Category.id, Category.name, func.count(Link.id))
        .join(Link, Link.category_id == Category.id, isouter=True)
        .group_by(Category.id, Category.name)
        .order_by(func.count(Link.id).desc())
    ).all()
    distribution = [
        {"id": category_id, "name": name, "value": int(count)}
        for category_id, name, count in distribution_rows
    ]

    return {
        "counts": {
            "links": total_links,
            "categories": total_categories,
            "users": total_users,
            "visits": total_visits,
            "clicks": total_clicks,
            "private_links": private_links,
            "today_visits": today_visits,
            "today_clicks": today_clicks,
        },
        "trend": list(buckets.values()),
        "top_links": top_links,
        "recent_links": recent_links,
        "distribution": distribution,
        "system": {
            "version": APP_VERSION,
            "db_type": settings.db_type,
            "app_name": settings.app.get("name", "iNav"),
            "server_time": now.isoformat(),
        },
    }


@router.get("/system/info")
def system_info(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return {
        "version": APP_VERSION,
        "app_name": settings.app.get("name", "iNav"),
        "db_type": settings.db_type,
        "database_url": settings.database_url.split("@")[-1]
        if settings.db_type == "mysql"
        else str(settings.sqlite_path),
        "server_time": datetime.now().isoformat(),
        "counts": {
            "links": _count(db, Link),
            "categories": _count(db, Category),
            "users": _count(db, User),
        },
    }


@router.post("/stats/reset")
def reset_stats(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Clear visit/click logs and reset every link's click counter."""
    db.execute(delete(ClickLog))
    db.execute(delete(VisitLog))
    db.execute(update(Link).values(clicks=0))
    db.commit()
    return {"ok": True, "message": "访问与点击统计已清空"}
