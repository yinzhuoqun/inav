"""Public site endpoints used by the bookmark homepage."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..defaults import DEFAULT_SETTINGS, SEARCH_ENGINES, public_settings
from ..deps import get_optional_user
from ..models import Category, ClickLog, Link, Setting, User, VisitLog
from ..schemas import UserOut

router = APIRouter(prefix="/api/public", tags=["public"])


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    real_ip = request.headers.get("x-real-ip", "")
    if real_ip:
        return real_ip.strip()[:64]
    return (request.client.host if request.client else "")[:64]


def _setting_values(db: Session) -> dict[str, str]:
    values = dict(DEFAULT_SETTINGS)
    for row in db.scalars(select(Setting)).all():
        values[row.key] = row.value
    return values


def _serialize_link(link: Link) -> dict:
    return {
        "id": link.id,
        "category_id": link.category_id,
        "title": link.title,
        "url": link.url,
        "standby_url": link.standby_url,
        "icon": link.icon,
        "description": link.description,
        "weight": link.weight,
        "clicks": link.clicks,
        "is_private": link.is_private,
        "is_top": link.is_top,
        "created_at": link.created_at.isoformat() if link.created_at else None,
    }


def _serialize_category(category: Category, links: list[Link]) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "icon": category.icon,
        "description": category.description,
        "weight": category.weight,
        "is_private": category.is_private,
        "parent_id": category.parent_id,
        "links": [_serialize_link(link) for link in links],
    }


@router.get("/settings")
def public_settings_only(db: Session = Depends(get_db)):
    """Lightweight settings endpoint used by login/admin pages for theming."""
    return {"settings": public_settings(_setting_values(db))}


@router.get("/stats")
def public_stats(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    """Lightweight live counters for the homepage footer/sidebar."""
    is_admin = bool(user and user.role == "admin")
    categories = db.scalars(select(Category)).all()
    visible_categories = [c for c in categories if is_admin or not c.is_private]
    visible_ids = {category.id for category in visible_categories}
    if visible_ids:
        links = db.scalars(select(Link).where(Link.category_id.in_(visible_ids))).all()
        if not is_admin:
            links = [link for link in links if not link.is_private]
    else:
        links = []

    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    visits_today = db.scalar(
        select(func.count(VisitLog.id)).where(VisitLog.created_at >= today_start)
    ) or 0

    return {
        "stats": {
            "links": len(links),
            "categories": len(visible_categories),
            "clicks": sum(link.clicks for link in links),
            "visits_today": visits_today,
        },
        "authenticated": bool(user),
    }


@router.get("/site")
def site(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    is_admin = bool(user and user.role == "admin")
    categories = db.scalars(
        select(Category).order_by(Category.weight.desc(), Category.id.asc())
    ).all()

    visible_categories = [
        c for c in categories if is_admin or not c.is_private
    ]
    visible_ids = {c.id for c in visible_categories}

    links = db.scalars(
        select(Link)
        .where(Link.category_id.in_(visible_ids) if visible_ids else False)
        .order_by(Link.is_top.desc(), Link.weight.desc(), Link.id.asc())
    ).all()
    links_by_category: dict[int, list[Link]] = {}
    for link in links:
        if not is_admin and link.is_private:
            continue
        links_by_category.setdefault(link.category_id, []).append(link)

    children_by_parent: dict[int, list[Category]] = {}
    for category in visible_categories:
        if category.parent_id:
            children_by_parent.setdefault(category.parent_id, []).append(category)

    def count_links(category_id: int) -> int:
        total = len(links_by_category.get(category_id, []))
        for child in children_by_parent.get(category_id, []):
            total += count_links(child.id)
        return total

    def collect_totals(category: dict) -> tuple[int, int]:
        link_count = len(category.get("links", []))
        click_count = sum(link.get("clicks", 0) for link in category.get("links", []))
        for child in category.get("children", []):
            child_links, child_clicks = collect_totals(child)
            link_count += child_links
            click_count += child_clicks
        return link_count, click_count

    roots = [c for c in visible_categories if not c.parent_id]

    def build(category: Category) -> dict:
        data = _serialize_category(category, links_by_category.get(category.id, []))
        data["link_count"] = count_links(category.id)
        data["children"] = [build(child) for child in children_by_parent.get(category.id, [])]
        return data

    tree = [build(category) for category in roots]

    total_links = 0
    total_clicks = 0
    for category_data in tree:
        links_count, clicks_count = collect_totals(category_data)
        total_links += links_count
        total_clicks += clicks_count

    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    visits_today = db.scalar(
        select(func.count(VisitLog.id)).where(VisitLog.created_at >= today_start)
    ) or 0

    values = _setting_values(db)
    current_engine = values.get("search_engine", "baidu")
    if current_engine not in SEARCH_ENGINES:
        current_engine = "baidu"

    return {
        "settings": public_settings(values),
        "search_engines": SEARCH_ENGINES,
        "categories": tree,
        "stats": {
            "links": total_links,
            "categories": len(visible_categories),
            "clicks": total_clicks,
            "visits_today": visits_today,
        },
        "authenticated": bool(user),
        "user": UserOut.model_validate(user).model_dump(mode="json") if user else None,
        "current_search_engine": current_engine,
    }


@router.post("/visit")
def record_visit(request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    path = request.query_params.get("path", "/")[:255] or "/"
    db.add(
        VisitLog(
            ip=ip,
            user_agent=request.headers.get("user-agent", "")[:255],
            path=path,
        )
    )
    db.commit()
    return {"ok": True, "recorded": True}


@router.post("/links/{link_id}/click")
def track_click(
    link_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    if link.is_private and not (user and user.role == "admin"):
        raise HTTPException(status_code=404, detail="链接不存在")
    category = db.get(Category, link.category_id)
    if category and category.is_private and not (user and user.role == "admin"):
        raise HTTPException(status_code=404, detail="链接不存在")

    link.clicks = (link.clicks or 0) + 1
    db.add(
        ClickLog(
            link_id=link.id,
            ip=client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:255],
        )
    )
    db.commit()
    return {"ok": True, "clicks": link.clicks}


@router.get("/health")
def health():
    return {"status": "ok", "app": "iNav"}
