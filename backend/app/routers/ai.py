"""AI-assisted bookmark categorization.

Uses any OpenAI-compatible chat completions endpoint (DeepSeek, Qwen, Kimi,
local Ollama, ...). The feature is **opt-in**: it stays invisible unless
``ai.enabled`` and ``ai.api_key`` are configured in ``config.yaml``.

Design notes
------------
* Results are *suggestions*. Nothing is written to the database here; the
  admin UI shows a preview and the user confirms before anything changes.
* Links are sent in batches so 100+ bookmarks cost a handful of requests.
* Private links are skipped by default (``ai.send_private_links``), because
  bookmark URLs often contain intranet hosts or access tokens.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import require_admin
from ..models import Category, Link, User

logger = logging.getLogger("inav.ai")

router = APIRouter(prefix="/api/admin/ai", tags=["admin-ai"])

MAX_LINKS_PER_CALL = 15
MAX_LINKS_PER_REQUEST = 300
MAX_DESCRIPTION_CHARS = 160

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)

SYSTEM_PROMPT = (
    "你是一个书签分类助手。根据分类列表，为每个书签选择最合适的一个分类。"
    "只能从给定分类中选择，不要编造新的分类。"
    "如果确实无法判断，选择最通用的分类，并给出较低的 confidence。"
    "只输出 JSON，不要输出任何解释性文字。"
)


class SuggestIn(BaseModel):
    link_ids: list[int] = Field(default_factory=list)
    q: str = ""
    category_id: int | None = None
    visibility: str = ""
    limit: int = Field(default=MAX_LINKS_PER_REQUEST, ge=1, le=MAX_LINKS_PER_REQUEST)
    offset: int = Field(default=0, ge=0)


class SuggestTextIn(BaseModel):
    title: str = Field(default="", max_length=255)
    url: str = Field(min_length=1, max_length=1024)
    description: str = Field(default="", max_length=500)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def _ai_config() -> dict[str, Any]:
    return settings.ai


def _configuration_error() -> str:
    cfg = _ai_config()
    if not cfg.get("enabled"):
        return "AI 功能未启用：请在 config.yaml 中设置 ai.enabled: true 后重启服务"
    if not str(cfg.get("api_key") or "").strip():
        return "缺少 AI API Key：请在 config.yaml 中填写 ai.api_key"
    if not str(cfg.get("base_url") or "").strip():
        return "缺少 ai.base_url"
    if not str(cfg.get("model") or "").strip():
        return "缺少 ai.model"
    return ""


@router.get("/status")
def ai_status(_: User = Depends(require_admin)):
    cfg = _ai_config()
    error = _configuration_error()
    return {
        "enabled": bool(cfg.get("enabled")),
        "configured": not error,
        "message": error,
        "model": str(cfg.get("model") or ""),
        "base_url": str(cfg.get("base_url") or ""),
        "batch_size": int(cfg.get("batch_size") or MAX_LINKS_PER_CALL),
        "send_private_links": bool(cfg.get("send_private_links")),
        "shorten_titles": bool(cfg.get("shorten_titles", True)),
    }


# ---------------------------------------------------------------------------
# Model call
# ---------------------------------------------------------------------------
def _endpoint() -> str:
    base = str(_ai_config().get("base_url") or "").rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def _chat(messages: list[dict[str, str]], timeout: float | None = None) -> str:
    cfg = _ai_config()
    if timeout is None:
        timeout = float(cfg.get("timeout") or 60)
    payload: dict[str, Any] = {
        "model": str(cfg.get("model")),
        "messages": messages,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
    }
    headers = {
        "Authorization": f"Bearer {cfg.get('api_key')}",
        "Content-Type": "application/json",
    }

    def _post(body: dict[str, Any]) -> httpx.Response:
        with httpx.Client(timeout=httpx.Timeout(timeout, connect=10.0)) as client:
            return client.post(_endpoint(), headers=headers, json=body)

    try:
        response = _post(payload)
        if response.status_code == 400:
            # Some providers reject response_format; retry without it.
            payload.pop("response_format", None)
            response = _post(payload)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502, detail=f"无法连接 AI 服务：{type(exc).__name__}"
        ) from exc

    if response.status_code == 401:
        raise HTTPException(status_code=502, detail="AI 服务鉴权失败，请检查 api_key")
    if response.status_code >= 400:
        detail = response.text[:200].replace("\n", " ")
        raise HTTPException(
            status_code=502, detail=f"AI 服务返回 {response.status_code}：{detail}"
        )

    try:
        data = response.json()
        return str(data["choices"][0]["message"]["content"])
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="AI 服务返回格式异常") from exc


def _parse_json(content: str) -> dict[str, Any]:
    text = _FENCE_RE.sub("", content.strip())
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start : end + 1]
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="AI 返回的内容不是有效 JSON") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=502, detail="AI 返回的 JSON 结构不正确")
    return parsed


def _category_lines(categories: list[Category], names: dict[int, str]) -> str:
    lines = []
    for category in categories:
        parent = names.get(category.parent_id) if category.parent_id else None
        label = f"{parent} / {category.name}" if parent else category.name
        description = (category.description or "").strip()
        suffix = f"（{description[:40]}）" if description else ""
        lines.append(f"- id={category.id} 名称：{label}{suffix}")
    return "\n".join(lines)


def _ask_for_categories(
    categories: list[Category],
    names: dict[int, str],
    items: list[dict[str, Any]],
    timeout: float | None = None,
) -> dict[int, dict[str, Any]]:
    """Return {index: {category_id, confidence, reason}} for the given items."""
    if not categories:
        raise HTTPException(status_code=400, detail="还没有分类，请先创建分类")
    if not items:
        return {}

    category_text = _category_lines(categories, names)
    link_lines = []
    for item in items:
        description = (item.get("description") or "").strip()[:MAX_DESCRIPTION_CHARS]
        link_lines.append(
            f'{{"index": {item["index"]}, "title": {json.dumps(item["title"], ensure_ascii=False)}, '
            f'"url": {json.dumps(item["url"], ensure_ascii=False)}, '
            f'"description": {json.dumps(description, ensure_ascii=False)}}}'
        )

    user_prompt = (
        "可选分类：\n"
        f"{category_text}\n\n"
        f"需要归类的书签（共 {len(items)} 条）：\n"
        + "\n".join(link_lines)
        + "\n\n请输出 JSON，格式为："
        '{"items":[{"index":1,"category_id":2,"confidence":0.85,"reason":"简短中文理由"}]}'
        "\nconfidence 取 0~1 之间的小数，reason 不超过 20 个汉字。"
        "必须为每一条书签都返回结果。"
    )

    content = _chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        timeout=timeout,
    )
    data = _parse_json(content)
    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        raise HTTPException(status_code=502, detail="AI 返回的 JSON 缺少 items 数组")

    valid_ids = {category.id for category in categories}
    result: dict[int, dict[str, Any]] = {}
    for entry in raw_items:
        if not isinstance(entry, dict):
            continue
        try:
            index = int(entry.get("index"))
            category_id = int(entry.get("category_id"))
        except (TypeError, ValueError):
            continue
        if category_id not in valid_ids:
            continue
        try:
            confidence = float(entry.get("confidence") or 0)
        except (TypeError, ValueError):
            confidence = 0.0
        confidence = max(0.0, min(1.0, confidence))
        reason = str(entry.get("reason") or "")[:60]
        result[index] = {
            "category_id": category_id,
            "confidence": round(confidence, 2),
            "reason": reason,
        }
    return result


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
def _load_categories(db: Session) -> tuple[list[Category], dict[int, str]]:
    categories = db.scalars(
        select(Category).order_by(Category.weight.desc(), Category.id.asc())
    ).all()
    names = {category.id: category.name for category in categories}
    return list(categories), names


@router.post("/suggest")
def suggest_categories(
    payload: SuggestIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    error = _configuration_error()
    if error:
        raise HTTPException(status_code=400, detail=error)

    categories, names = _load_categories(db)
    if not categories:
        raise HTTPException(status_code=400, detail="还没有分类，请先创建分类")

    conditions = []
    if payload.link_ids:
        conditions.append(Link.id.in_(payload.link_ids))
    else:
        if payload.q.strip():
            keyword = f"%{payload.q.strip()}%"
            conditions.append(
                or_(
                    Link.title.ilike(keyword),
                    Link.url.ilike(keyword),
                    Link.description.ilike(keyword),
                )
            )
        if payload.category_id:
            conditions.append(Link.category_id == payload.category_id)
        if payload.visibility == "private":
            conditions.append(Link.is_private.is_(True))
        elif payload.visibility == "public":
            conditions.append(Link.is_private.is_(False))

    links = db.scalars(
        select(Link)
        .where(*conditions)
        .order_by(Link.weight.desc(), Link.id.desc())
        .offset(payload.offset if not payload.link_ids else 0)
        .limit(payload.limit)
    ).all()

    skip_private = not bool(_ai_config().get("send_private_links"))
    private_category_ids = {c.id for c in categories if c.is_private}
    candidates = []
    skipped = []
    for link in links:
        is_private = link.is_private or link.category_id in private_category_ids
        if skip_private and is_private:
            skipped.append(
                {
                    "link_id": link.id,
                    "title": link.title,
                    "reason": "私密书签默认不发送给 AI（可在 config.yaml 开启 ai.send_private_links）",
                }
            )
            continue
        candidates.append(link)

    if not candidates:
        return {
            "configured": True,
            "suggestions": [],
            "skipped": skipped,
            "counts": {"total": len(links), "suggested": 0, "skipped": len(skipped)},
        }

    batch_size = max(1, min(int(_ai_config().get("batch_size") or MAX_LINKS_PER_CALL), 30))
    category_names = names
    suggestions: list[dict[str, Any]] = []
    failed = 0

    for offset in range(0, len(candidates), batch_size):
        chunk = candidates[offset : offset + batch_size]
        items = [
            {
                "index": position + 1,
                "title": link.title,
                "url": link.url,
                "description": link.description or "",
            }
            for position, link in enumerate(chunk)
        ]
        try:
            answer = _ask_for_categories(categories, category_names, items)
        except HTTPException:
            failed += len(chunk)
            continue
        for position, link in enumerate(chunk):
            picked = answer.get(position + 1)
            if not picked:
                continue
            current_name = category_names.get(link.category_id)
            suggestions.append(
                {
                    "link_id": link.id,
                    "title": link.title,
                    "url": link.url,
                    "current_category_id": link.category_id,
                    "current_category_name": current_name,
                    "category_id": picked["category_id"],
                    "category_name": category_names.get(picked["category_id"], ""),
                    "confidence": picked["confidence"],
                    "reason": picked["reason"],
                    "changed": picked["category_id"] != link.category_id,
                }
            )

    if failed and not suggestions:
        raise HTTPException(status_code=502, detail="AI 调用失败，请检查模型配置或稍后重试")

    return {
        "configured": True,
        "suggestions": suggestions,
        "skipped": skipped,
        "failed": failed,
        "counts": {
            "total": len(links),
            "suggested": len(suggestions),
            "skipped": len(skipped),
            "failed": failed,
        },
    }


@router.post("/suggest-for-link")
def suggest_for_link(
    payload: SuggestTextIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    error = _configuration_error()
    if error:
        raise HTTPException(status_code=400, detail=error)

    categories, names = _load_categories(db)
    if not categories:
        raise HTTPException(status_code=400, detail="还没有分类，请先创建分类")

    answer = _ask_for_categories(
        categories,
        names,
        [
            {
                "index": 1,
                "title": payload.title.strip(),
                "url": payload.url.strip(),
                "description": payload.description.strip(),
            }
        ],
    )
    picked = answer.get(1)
    if not picked:
        raise HTTPException(status_code=502, detail="AI 没有返回可用的分类建议")

    return {
        "category_id": picked["category_id"],
        "category_name": names.get(picked["category_id"], ""),
        "confidence": picked["confidence"],
        "reason": picked["reason"],
    }


def try_suggest_category(
    db: Session,
    title: str,
    url: str,
    description: str = "",
    timeout: float = 8.0,
) -> dict[str, Any] | None:
    """Best-effort suggestion for background callers (e.g. quick add).

    Never raises: returns ``None`` when AI is disabled, misconfigured, slow or
    returns something unusable, so the caller can fall back to its default.
    """
    if _configuration_error():
        return None
    try:
        categories, names = _load_categories(db)
        if not categories:
            return None
        answer = _ask_for_categories(
            categories,
            names,
            [
                {
                    "index": 1,
                    "title": title,
                    "url": url,
                    "description": description,
                }
            ],
            timeout=timeout,
        )
        picked = answer.get(1)
        if not picked:
            return None
        return {
            "category_id": picked["category_id"],
            "category_name": names.get(picked["category_id"], ""),
            "confidence": picked["confidence"],
            "reason": picked["reason"],
        }
    except Exception:  # noqa: BLE001 - genuinely best effort
        logger.warning("AI quick categorization failed, falling back", exc_info=True)
        return None


SITE_GUESS_PROMPT = (
    "你是一个网站信息助手。根据用户给出的网址和域名，判断这是哪个网站，"
    "给出该网站常用的名称（中文优先，没有中文名就用原名）和一句简短描述。"
    "如果不确定，title 和 description 都返回空字符串，不要编造。"
    '只输出 JSON，格式：{"title": "", "description": ""}'
)


def try_guess_site_info(url: str, timeout: float = 12.0) -> dict[str, str] | None:
    """Best-effort site name/description guess from a URL when page parsing failed.

    Never raises: returns ``None`` when AI is disabled, misconfigured, slow or
    returns something unusable, so the caller can fall back to the domain name.
    """
    if _configuration_error():
        return None
    try:
        content = _chat(
            [
                {"role": "system", "content": SITE_GUESS_PROMPT},
                {"role": "user", "content": f"网址：{url}"},
            ],
            timeout=timeout,
        )
        data = _parse_json(content)
    except Exception as exc:  # noqa: BLE001 - genuinely best effort
        logger.warning("AI site info guess failed for %s: %s", url, exc)
        return None
    title = str(data.get("title") or "").strip()[:120]
    if not title:
        return None
    description = str(data.get("description") or "").strip()[:240]
    return {"title": title, "description": description}


TITLE_SHORTEN_MAX_LENGTH = 20
_TITLE_SEPARATOR_RE = re.compile(r"\s[-–—|｜]\s|[|｜]|[:：]|»")


def needs_title_shorten(title: str) -> bool:
    """Only long titles or titles with separators are worth an AI rewrite."""
    if len(title) > TITLE_SHORTEN_MAX_LENGTH:
        return True
    return bool(_TITLE_SEPARATOR_RE.search(title))


TITLE_PROMPT = (
    "你是一个书签整理助手。根据网页标题、描述和网址，给出适合作为书签/导航卡片显示的简洁标题。"
    "要求：去掉站点名后缀、营销口号、SEO 关键词堆叠，保留品牌或产品名；"
    "一般 2~10 个字，使用该网站通用的中文名称（没有中文名则用原名）；不要编造。"
    '只输出 JSON，格式：{"title": ""}'
)


def try_shorten_title(
    title: str,
    url: str,
    description: str = "",
    timeout: float = 12.0,
) -> str | None:
    """Best-effort concise bookmark title generated by AI.

    Never raises: returns ``None`` when AI is disabled, misconfigured, slow or
    returns something unusable, so the caller can keep the original title.
    """
    if _configuration_error() or not title.strip():
        return None
    if not bool(_ai_config().get("shorten_titles", True)):
        return None
    try:
        content = _chat(
            [
                {"role": "system", "content": TITLE_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"网址：{url}\n"
                        f"标题：{title.strip()}\n"
                        f"描述：{description.strip()[:300]}"
                    ),
                },
            ],
            timeout=timeout,
        )
        data = _parse_json(content)
    except Exception as exc:  # noqa: BLE001 - genuinely best effort
        logger.warning("AI title shorten failed for %s: %s", url, exc)
        return None
    result = re.sub(r"\s+", " ", str(data.get("title") or "")).strip()
    result = result.strip('"“”「」')
    if not result or len(result) > 120:
        return None
    return result
