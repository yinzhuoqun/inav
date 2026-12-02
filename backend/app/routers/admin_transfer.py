"""Bookmark import / export (Netscape HTML and JSON)."""

from __future__ import annotations

import html
import json
from datetime import datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import Category, Link, User
from ..schemas import ImportResult

router = APIRouter(prefix="/api/admin", tags=["admin-transfer"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024
_SKIP_FOLDERS = {
    "书签栏",
    "书签工具栏",
    "收藏夹",
    "收藏栏",
    "bookmarks",
    "bookmarks bar",
    "bookmarks toolbar",
    "favorites",
    "favorites bar",
    "other bookmarks",
    "其他书签",
}


def _ts(value: datetime | None) -> int:
    try:
        return int((value or datetime.now()).timestamp())
    except (OverflowError, OSError):
        return int(datetime.now().timestamp())


def _export_json(db: Session) -> bytes:
    categories = db.scalars(
        select(Category).order_by(Category.weight.desc(), Category.id.asc())
    ).all()
    links = db.scalars(
        select(Link).order_by(Link.category_id.asc(), Link.weight.desc(), Link.id.asc())
    ).all()
    payload = {
        "app": "iNav",
        "version": 1,
        "exported_at": datetime.now().isoformat(),
        "categories": [
            {
                "id": category.id,
                "name": category.name,
                "icon": category.icon,
                "description": category.description,
                "weight": category.weight,
                "is_private": category.is_private,
                "parent_id": category.parent_id,
            }
            for category in categories
        ],
        "links": [
            {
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
            }
            for link in links
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _export_html(db: Session) -> bytes:
    categories = db.scalars(
        select(Category).order_by(Category.weight.desc(), Category.id.asc())
    ).all()
    links = db.scalars(
        select(Link).order_by(Link.weight.desc(), Link.id.asc())
    ).all()
    by_category: dict[int, list[Link]] = {}
    for link in links:
        by_category.setdefault(link.category_id, []).append(link)
    children: dict[int, list[Category]] = {}
    roots: list[Category] = []
    for category in categories:
        if category.parent_id:
            children.setdefault(category.parent_id, []).append(category)
        else:
            roots.append(category)

    now_ts = _ts(datetime.now())
    out: list[str] = [
        "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
        "<TITLE>iNav Bookmarks</TITLE>",
        "<H1>iNav Bookmarks</H1>",
        "<DL><p>",
    ]

    def render_link(link: Link, indent: str) -> None:
        out.append(
            f'{indent}<DT><A HREF="{html.escape(link.url, quote=True)}" '
            f'ADD_DATE="{_ts(link.created_at)}"'
            + (f' ICON="{html.escape(link.icon, quote=True)}"' if link.icon else "")
            + f">{html.escape(link.title)}</A>"
        )
        if link.description:
            out.append(f"{indent}<DD>{html.escape(link.description)}")

    def render_category(category: Category, indent: str) -> None:
        out.append(f"{indent}<DT><H3 ADD_DATE=\"{_ts(category.created_at)}\">{html.escape(category.name)}</H3>")
        out.append(f"{indent}<DL><p>")
        for link in by_category.get(category.id, []):
            render_link(link, indent + "    ")
        for child in children.get(category.id, []):
            render_category(child, indent + "    ")
        out.append(f"{indent}</DL><p>")

    for root in roots:
        render_category(root, "    ")
    out.append("</DL><p>")
    return "\n".join(out).encode("utf-8")


@router.get("/export")
def export_bookmarks(
    format: str = Query(default="json", pattern="^(json|html)$"),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    if format == "html":
        content = _export_html(db)
        media_type = "text/html; charset=utf-8"
        filename = f"inav-bookmarks-{stamp}.html"
    else:
        content = _export_json(db)
        media_type = "application/json; charset=utf-8"
        filename = f"inav-bookmarks-{stamp}.json"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Import
# ---------------------------------------------------------------------------
class _NetscapeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str | None] = []
        self.pending_folder: str | None = None
        self.capture: str | None = None
        self.parts: list[str] = []
        self.current_href = ""
        self.current_add_date = ""
        self.entries: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if tag == "h3":
            self.capture = "h3"
            self.parts = []
        elif tag == "a":
            self.capture = "a"
            self.parts = []
            self.current_href = attributes.get("href", "")
            self.current_add_date = attributes.get("add_date", "")
        elif tag == "dl":
            if self.pending_folder:
                self.stack.append(self.pending_folder)
                self.pending_folder = None
            else:
                self.stack.append(None)

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h3" and self.capture == "h3":
            name = "".join(self.parts).strip()
            self.pending_folder = name or None
            self.capture = None
            self.parts = []
        elif tag == "a" and self.capture == "a":
            title = "".join(self.parts).strip()
            path = [name for name in self.stack if name]
            self.entries.append(
                {
                    "path": path,
                    "title": title,
                    "url": self.current_href,
                    "add_date": self.current_add_date,
                }
            )
            self.capture = None
            self.parts = []
            self.current_href = ""
            self.current_add_date = ""
        elif tag == "dl":
            if self.stack:
                self.stack.pop()


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _is_private(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "private"}


def _is_top(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "top"}


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_timestamp(value: Any) -> datetime | None:
    if isinstance(value, (int, float)) and value > 0:
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
    else:
        return None
    try:
        return datetime.fromtimestamp(number)
    except (OverflowError, OSError, ValueError):
        return None


def _valid_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


class _Importer:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.categories = db.scalars(select(Category)).all()
        # Old ids from the imported file must never collide with existing DB ids.
        self.by_id: dict[int, Category] = {}
        self.by_name: dict[tuple[int | None, str], Category] = {
            (category.parent_id, category.name): category for category in self.categories
        }
        self.existing_urls = {
            (url or "").rstrip("/").lower() for url in db.scalars(select(Link.url)).all()
        }
        self.result = ImportResult()
        self._seen_import_urls: set[str] = set()

    def ensure_category(
        self,
        name: str,
        parent: Category | None = None,
        icon: str = "fa fa-folder",
        description: str = "",
        is_private: bool = False,
        weight: int = 0,
    ) -> Category:
        name = (name or "").strip()[:80] or "未分类"
        parent_id = parent.id if parent else None
        existing = self.by_name.get((parent_id, name))
        if existing:
            return existing
        category = Category(
            name=name,
            icon=icon or "fa fa-folder",
            description=description or "",
            weight=weight,
            is_private=is_private,
            parent_id=parent_id,
        )
        self.db.add(category)
        self.db.flush()
        self.by_name[(parent_id, name)] = category
        self.result.categories_created += 1
        return category

    def add_link(
        self,
        category: Category,
        title: str,
        url: str,
        description: str = "",
        icon: str = "",
        weight: int = 0,
        is_private: bool = False,
        is_top: bool = False,
        clicks: int = 0,
        created_at: datetime | None = None,
    ) -> bool:
        url = (url or "").strip()
        if not _valid_url(url):
            return False
        normalized = url.rstrip("/").lower()
        if normalized in self.existing_urls or normalized in self._seen_import_urls:
            self.result.links_skipped += 1
            return False
        link = Link(
            category_id=category.id,
            title=(title or urlparse(url).netloc)[:255],
            url=url,
            description=description or "",
            icon=icon or "",
            weight=_as_int(weight),
            is_private=is_private,
            is_top=is_top,
            clicks=max(0, _as_int(clicks)),
            created_at=created_at or datetime.now(),
        )
        self.db.add(link)
        self._seen_import_urls.add(normalized)
        self.result.links_created += 1
        return True

    def import_json(self, payload: Any) -> None:
        if isinstance(payload, list):
            payload = {"categories": [], "links": payload}
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="JSON 格式不正确")
        raw_categories = payload.get("categories") or []
        raw_links = payload.get("links") or []
        if not isinstance(raw_categories, list) or not isinstance(raw_links, list):
            raise HTTPException(status_code=400, detail="JSON 必须包含 categories / links 数组")

        pending_parents: list[tuple[Category, int | None]] = []
        for raw in raw_categories:
            if not isinstance(raw, dict):
                continue
            name = str(raw.get("name") or "").strip()
            if not name:
                continue
            category = self.ensure_category(
                name=name,
                icon=str(raw.get("icon") or raw.get("font_icon") or "fa fa-folder"),
                description=str(raw.get("description") or ""),
                is_private=_is_private(raw.get("is_private", raw.get("property", False))),
                weight=_as_int(raw.get("weight")),
            )
            old_id = raw.get("id")
            if old_id is not None:
                try:
                    self.by_id.setdefault(int(old_id), category)
                except (TypeError, ValueError):
                    pass
            parent_ref = raw.get("parent_id", raw.get("fid"))
            try:
                parent_ref = int(parent_ref) if parent_ref not in (None, "", 0, "0") else None
            except (TypeError, ValueError):
                parent_ref = None
            if parent_ref:
                pending_parents.append((category, parent_ref))

        for category, parent_ref in pending_parents:
            parent = self.by_id.get(parent_ref)
            if parent and parent.id != category.id and parent.parent_id is None:
                category.parent_id = parent.id
                self.db.flush()
                old_key = (None, category.name)
                if self.by_name.get(old_key) is category:
                    del self.by_name[old_key]
                self.by_name[(parent.id, category.name)] = category
            else:
                self.result.errors.append(
                    f"分类「{category.name}」的父级未找到，已作为一级分类导入"
                )

        self.db.flush()
        for raw in raw_links:
            if not isinstance(raw, dict):
                continue
            url = str(raw.get("url") or "").strip()
            if not _valid_url(url):
                self.result.errors.append(f"跳过无效链接：{url or '(空)'}")
                continue
            category_ref = raw.get("category_id", raw.get("fid"))
            try:
                category_ref = int(category_ref) if category_ref not in (None, "") else None
            except (TypeError, ValueError):
                category_ref = None
            category = self.by_id.get(category_ref) if category_ref else None
            if not category:
                category_name = raw.get("category_name")
                category = (
                    self.by_name.get((None, str(category_name)), None)
                    if category_name
                    else None
                )
            if not category:
                category = self.ensure_category("未分类")
            created_at = _as_timestamp(raw.get("add_time") or raw.get("created_at"))
            self.add_link(
                category=category,
                title=str(raw.get("title") or ""),
                url=url,
                description=str(raw.get("description") or ""),
                icon=str(raw.get("icon") or raw.get("font_icon") or ""),
                weight=_as_int(raw.get("weight")),
                is_private=_is_private(raw.get("is_private", raw.get("property", False))),
                is_top=_is_top(raw.get("is_top", raw.get("topping", False))),
                clicks=_as_int(raw.get("clicks") or raw.get("click")),
                created_at=created_at,
            )

    def import_netscape(self, text: str) -> None:
        parser = _NetscapeParser()
        try:
            parser.feed(text)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"书签 HTML 解析失败：{exc}") from exc
        if not parser.entries:
            raise HTTPException(status_code=400, detail="没有在文件中找到书签链接")
        for entry in parser.entries:
            path = [
                part.strip()
                for part in entry["path"]
                if part.strip() and part.strip().lower() not in _SKIP_FOLDERS
            ]
            parent: Category | None = None
            if len(path) >= 2:
                parent = self.ensure_category(path[-2])
            category = self.ensure_category(path[-1] if path else "未分类", parent=parent)
            self.add_link(
                category=category,
                title=entry["title"],
                url=entry["url"],
                created_at=datetime.fromtimestamp(int(entry["add_date"]))
                if str(entry.get("add_date", "")).isdigit()
                else None,
            )


@router.post("/import", response_model=ImportResult)
async def import_bookmarks(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="文件为空")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="文件不能超过 15MB")
    text = _decode(data)
    importer = _Importer(db)

    stripped = text.lstrip()
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"JSON 解析失败：{exc}") from exc
        importer.import_json(payload)
    elif "<a " in text.lower() or "<dl" in text.lower():
        importer.import_netscape(text)
    else:
        raise HTTPException(status_code=400, detail="无法识别文件格式，请上传书签 HTML 或 JSON")

    db.commit()
    if importer.result.errors:
        importer.result.errors = importer.result.errors[:20]
    return importer.result
