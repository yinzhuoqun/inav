"""Admin link (bookmark) management endpoints."""

from __future__ import annotations

import html
import re
from urllib.parse import urljoin, urlparse

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import Category, Link, User
from ..schemas import BatchActionIn, FetchMetaIn, LinkAdminOut, LinkIn, LinkReorderIn, LinkUpdateIn
from .ai import needs_title_shorten, try_guess_site_info, try_shorten_title

router = APIRouter(prefix="/api/admin/links", tags=["admin-links"])


def _category_exists(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=400, detail="所选分类不存在")
    return category


def _to_out(link: Link, category_name: str | None) -> dict:
    data = LinkAdminOut.model_validate(link).model_dump()
    data["category_name"] = category_name or "未分类"
    return data


def _category_ids(db: Session, category_id: int, with_children: bool) -> list[int]:
    ids = [category_id]
    if with_children:
        ids.extend(
            db.scalars(select(Category.id).where(Category.parent_id == category_id)).all()
        )
    return ids


@router.get("")
def list_links(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    q: str = "",
    category_id: int | None = None,
    visibility: str = "",
    sort: str = "weight",
    with_children: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    conditions = []
    if q.strip():
        keyword = f"%{q.strip()}%"
        conditions.append(
            or_(
                Link.title.ilike(keyword),
                Link.url.ilike(keyword),
                Link.description.ilike(keyword),
            )
        )
    if category_id:
        conditions.append(Link.category_id.in_(_category_ids(db, category_id, with_children)))
    if visibility == "private":
        conditions.append(Link.is_private.is_(True))
    elif visibility == "public":
        conditions.append(Link.is_private.is_(False))

    total = int(
        db.scalar(select(func.count(Link.id)).where(*conditions)) if conditions else db.scalar(select(func.count(Link.id)))
    ) or 0

    order_by = {
        "weight": (Link.is_top.desc(), Link.weight.desc(), Link.id.desc()),
        "created": (Link.created_at.desc(), Link.id.desc()),
        "clicks": (Link.clicks.desc(), Link.id.desc()),
        "title": (Link.title.asc(), Link.id.asc()),
    }.get(sort, (Link.is_top.desc(), Link.weight.desc(), Link.id.desc()))

    rows = db.execute(
        select(Link, Category.name)
        .join(Category, Category.id == Link.category_id, isouter=True)
        .where(*conditions)
        .order_by(*order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [_to_out(link, category_name) for link, category_name in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{link_id}")
def get_link(
    link_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    category_name = link.category.name if link.category else None
    return _to_out(link, category_name)


@router.post("", response_model=LinkAdminOut)
def create_link(
    payload: LinkIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = _category_exists(db, payload.category_id)
    link = Link(
        category_id=payload.category_id,
        title=payload.title,
        url=payload.url,
        standby_url=payload.standby_url,
        icon=payload.icon,
        description=payload.description,
        weight=payload.weight,
        is_private=payload.is_private,
        is_top=payload.is_top,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return _to_out(link, category.name)


@router.put("/{link_id}", response_model=LinkAdminOut)
def update_link(
    link_id: int,
    payload: LinkUpdateIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"]:
        _category_exists(db, data["category_id"])
    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=400, detail="标题不能为空")
        link.title = title
    for field in (
        "url",
        "standby_url",
        "icon",
        "description",
        "category_id",
        "weight",
        "is_private",
        "is_top",
    ):
        if field in data and data[field] is not None:
            setattr(link, field, data[field])
    db.commit()
    db.refresh(link)
    return _to_out(link, link.category.name if link.category else None)


@router.post("/reorder")
def reorder_links(
    payload: LinkReorderIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    _category_exists(db, payload.category_id)
    links = db.scalars(
        select(Link).where(
            Link.category_id == payload.category_id,
            Link.id.in_(payload.ids),
        )
    ).all()
    by_id = {link.id: link for link in links}
    ordered = [by_id[link_id] for link_id in payload.ids if link_id in by_id]
    total = len(ordered)
    for index, link in enumerate(ordered):
        link.weight = (total - index) * 10
    db.commit()
    return {"ok": True, "affected": total}


@router.delete("/{link_id}")
def delete_link(
    link_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)
):
    link = db.get(Link, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    db.delete(link)
    db.commit()
    return {"ok": True}


@router.post("/batch")
def batch_action(
    payload: BatchActionIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    links = db.scalars(select(Link).where(Link.id.in_(payload.ids))).all()
    if not links:
        return {"ok": True, "affected": 0}

    if payload.action == "move":
        if not payload.category_id:
            raise HTTPException(status_code=400, detail="请选择目标分类")
        _category_exists(db, payload.category_id)
        for link in links:
            link.category_id = payload.category_id
    elif payload.action == "delete":
        for link in links:
            db.delete(link)
    elif payload.action == "private":
        for link in links:
            link.is_private = True
    elif payload.action == "public":
        for link in links:
            link.is_private = False
    elif payload.action == "top":
        for link in links:
            link.is_top = True
    elif payload.action == "untop":
        for link in links:
            link.is_top = False

    db.commit()
    return {"ok": True, "affected": len(links)}


_META_DESCRIPTION_PATTERNS = [
    re.compile(
        r'<meta[^>]+(?:name|property)\s*=\s*["\'](?:description|og:description)["\'][^>]*content\s*=\s*["\']([^"\']*)["\']',
        re.I | re.S,
    ),
    re.compile(
        r'<meta[^>]+content\s*=\s*["\']([^"\']*)["\'][^>]*(?:name|property)\s*=\s*["\'](?:description|og:description)["\']',
        re.I | re.S,
    ),
]
_LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.I | re.S)
_ATTR_RE = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*["\']([^"\']*)["\']')
_SIZE_RE = re.compile(r"(\d+)\s*x\s*(\d+)", re.I)


def _icon_size(sizes: str, href: str, rel: str) -> int:
    value = (sizes or "").strip().lower()
    if "any" in value:
        return 512
    matches = [max(int(w), int(h)) for w, h in _SIZE_RE.findall(value)]
    if matches:
        return max(matches)
    if href.lower().split("?")[0].endswith(".svg"):
        return 512
    if "apple-touch-icon" in rel:
        return 180
    if "mask-icon" in rel:
        return 16
    return 32


def _collect_html_icons(text: str, base_url: str) -> tuple[list[tuple[int, int, str]], str]:
    candidates: list[tuple[int, int, str]] = []
    manifest_url = ""
    for tag in _LINK_TAG_RE.findall(text):
        attrs = {name.lower(): value for name, value in _ATTR_RE.findall(tag)}
        rel = attrs.get("rel", "").lower()
        href = html.unescape(attrs.get("href", "").strip())
        if not href:
            continue
        if "manifest" in rel.split():
            if not manifest_url:
                manifest_url = urljoin(base_url, href)
            continue
        if "icon" not in rel:
            continue
        priority = 2 if "apple-touch-icon" in rel else (0 if "mask-icon" in rel else 1)
        size = _icon_size(attrs.get("sizes", ""), href, rel)
        candidates.append((size, priority, urljoin(base_url, href)))
    return candidates, manifest_url


def _collect_manifest_icons(client: httpx.Client, manifest_url: str) -> list[tuple[int, int, str]]:
    if not manifest_url:
        return []
    try:
        response = client.get(manifest_url, timeout=httpx.Timeout(5.0, connect=4.0))
        if response.status_code != 200:
            return []
        data = response.json()
    except Exception:  # noqa: BLE001 - manifest is optional
        return []
    icons = data.get("icons") if isinstance(data, dict) else None
    if not isinstance(icons, list):
        return []
    result: list[tuple[int, int, str]] = []
    for item in icons:
        if not isinstance(item, dict):
            continue
        src = str(item.get("src") or "").strip()
        if not src:
            continue
        size = _icon_size(str(item.get("sizes") or ""), src, "icon")
        if "svg" in str(item.get("type") or "").lower() or "svg" in src.lower():
            size = max(size, 512)
        result.append((size, 1, urljoin(manifest_url, src)))
    return result


def _is_valid_icon(client: httpx.Client, url: str) -> bool:
    try:
        response = client.get(url, timeout=httpx.Timeout(5.0, connect=4.0))
    except Exception:  # noqa: BLE001 - probing is best effort
        return False
    if response.status_code != 200 or not response.content:
        return False
    content_type = response.headers.get("content-type", "").lower()
    if not content_type.startswith("image"):
        return False
    if "svg" in content_type:
        return True
    return not response.content[:64].lstrip().startswith(b"<")


def _pick_best_icon(client: httpx.Client, text: str, base_url: str) -> str:
    candidates, manifest_url = _collect_html_icons(text, base_url)
    candidates.extend(_collect_manifest_icons(client, manifest_url))
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    seen: set[str] = set()
    for _, _, href in candidates:
        if href in seen:
            continue
        seen.add(href)
        if _is_valid_icon(client, href):
            return href
    for path in ("/apple-touch-icon.png", "/apple-touch-icon-precomposed.png", "/favicon.ico"):
        target = urljoin(base_url, path)
        if target in seen:
            continue
        if _is_valid_icon(client, target):
            return target
    return ""


_PAGE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def fetch_page_meta(url: str) -> tuple[str, str, str]:
    """Fetch a page and return ``(html_text, final_url, best_icon_url)``."""
    with httpx.Client(
        follow_redirects=True,
        timeout=httpx.Timeout(10.0, connect=6.0),
        verify=False,
        headers=_PAGE_HEADERS,
    ) as client:
        response = client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type and "text" not in content_type:
            raise HTTPException(status_code=400, detail="目标不是网页，请手动填写信息")
        text = response.text[:600_000]
        final_url = str(response.url)
        try:
            icon = _pick_best_icon(client, text, final_url)
        except Exception:  # noqa: BLE001 - icon lookup must not break metadata
            icon = ""
    return text, final_url, icon


@router.post("/fetch-meta")
def fetch_meta(payload: FetchMetaIn, _: User = Depends(require_admin)):
    url = payload.url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="请输入有效的 http(s) 链接")

    try:
        text, final_url, icon = fetch_page_meta(url)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=400, detail=f"无法访问该链接（{type(exc).__name__}），请手动填写"
        ) from exc

    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    title = html.unescape(title_match.group(1)).strip() if title_match else ""
    title = re.sub(r"\s+", " ", title)[:255]

    description = ""
    for pattern in _META_DESCRIPTION_PATTERNS:
        match = pattern.search(text)
        if match:
            description = html.unescape(match.group(1)).strip()
            break

    if not title:
        guessed = try_guess_site_info(url)
        if guessed:
            title = guessed["title"]
            if not description and guessed["description"]:
                description = guessed["description"]
    else:
        if needs_title_shorten(title):
            short_title = try_shorten_title(title, url, description)
            if short_title:
                title = short_title
    if not title:
        title = parsed.netloc

    return {
        "title": title,
        "description": re.sub(r"\s+", " ", description)[:500],
        "icon": icon,
        "final_url": final_url,
    }
