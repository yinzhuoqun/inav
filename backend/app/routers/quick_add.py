"""Browser quick-add endpoint and bookmarklet support."""

from __future__ import annotations

import logging
from datetime import datetime
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import require_admin
from ..models import ApiToken, Category, Link, Setting, User
from ..schemas import QuickAddIn
from ..security import generate_api_token
from . import ai as ai_service
from .admin_links import fetch_page_meta

logger = logging.getLogger("inav.quick_add")

router = APIRouter(tags=["quick-add"])

QUICK_ADD_AI_TIMEOUT = 8.0

QUICK_ADD_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>快速添加到 iNav</title>
<link rel="icon" href="/favicon.svg">
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;
  font-family:'PingFang SC','Microsoft YaHei','Segoe UI',system-ui,sans-serif;
  background:radial-gradient(700px 430px at 15% -10%,rgba(56,189,248,.22),transparent 65%),
             radial-gradient(500px 380px at 100% 100%,rgba(16,185,129,.12),transparent 65%),#eef2f7;
  color:#16202e;padding:22px}
.card{width:100%;max-width:420px;background:#fff;border:1px solid #e6ebf2;border-radius:22px;
  padding:24px;box-shadow:0 24px 60px rgba(15,23,42,.12);text-align:center;position:relative;overflow:hidden}
.card::before{content:'';position:absolute;inset:0 0 auto;height:5px;
  background:linear-gradient(90deg,#38bdf8,#1e9fff,#10b981)}
.brand{display:flex;align-items:center;justify-content:center;gap:9px;margin:2px 0 20px;
  font-size:17px;font-weight:800;letter-spacing:-.3px;color:#0f172a}
.logo{width:30px;height:30px;border-radius:9px;display:grid;place-items:center;
  background:linear-gradient(135deg,#38bdf8,#1e9fff);box-shadow:0 7px 18px rgba(30,159,255,.3)}
.logo svg{width:15px;height:15px;fill:#fff}
h1{margin:0 0 7px;font-size:20px;letter-spacing:-.4px}
p{margin:0;font-size:12.5px;line-height:1.7;color:#64748b}
.url{max-width:100%;margin-top:9px;font-size:10.5px;color:#94a3b8;overflow:hidden;
  white-space:nowrap;text-overflow:ellipsis;background:#f8fafc;border:1px solid #eef2f7;
  border-radius:8px;padding:7px 10px}
.spinner{width:34px;height:34px;margin:10px auto 15px;border:3px solid #e2e8f0;
  border-top-color:#1e9fff;border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.state.hidden{display:none}
.success-icon,.error-icon{width:50px;height:50px;margin:6px auto 14px;border-radius:50%;
  display:grid;place-items:center;font-size:24px;font-weight:800}
.success-icon{background:#d1fae5;color:#059669}
.error-icon{background:#fee2e2;color:#dc2626}
.meta{margin:14px 0;padding:11px 13px;border-radius:11px;background:#f8fafc;
  border:1px solid #eef2f7;text-align:left}
.meta strong{display:block;font-size:12.5px;color:#334155;line-height:1.5;word-break:break-all}
.meta span{display:block;margin-top:4px;font-size:10.5px;color:#94a3b8}
.meta .ai-badge{display:inline-flex;align-items:center;gap:4px;margin-top:7px;
  font-size:9.5px;font-weight:600;color:#0369a1;background:#e0f2fe;
  border-radius:99px;padding:2px 8px}
.meta .ai-badge[hidden]{display:none}
.actions{display:flex;justify-content:center;gap:8px;margin-top:17px}
.actions button,.actions a{appearance:none;border:0;border-radius:10px;padding:9px 15px;
  font-family:inherit;font-size:12px;font-weight:600;text-decoration:none;cursor:pointer}
.actions button{background:#f1f5f9;color:#475467}
.actions a{background:#1e9fff;color:#fff;box-shadow:0 7px 18px rgba(30,159,255,.25)}
.actions button:hover,.actions a:hover{filter:brightness(.97)}
</style>
</head>
<body>
<main class="card">
  <div class="brand">
    <span class="logo"><svg viewBox="0 0 24 24"><path d="M6 3h12a2 2 0 0 1 2 2v16l-8-4.5L4 21V5a2 2 0 0 1 2-2z"/></svg></span>
    iNav
  </div>

  <section id="loading" class="state">
    <div class="spinner"></div>
    <h1>正在收藏当前页面</h1>
    <p>马上就好，正在写入你的书签库…</p>
    <div class="url" id="loading-url"></div>
  </section>

  <section id="success" class="state hidden">
    <div class="success-icon">✓</div>
    <h1 id="success-title">已添加到 iNav</h1>
    <p id="success-msg">书签已保存</p>
    <div class="meta">
      <strong id="result-title"></strong>
      <span id="result-category"></span>
      <span id="result-ai" class="ai-badge" hidden></span>
    </div>
    <div class="actions">
      <button type="button" onclick="window.close()">关闭</button>
      <a id="open-link" href="#" target="_blank" rel="noopener">打开网页</a>
    </div>
  </section>

  <section id="error" class="state hidden">
    <div class="error-icon">!</div>
    <h1>添加失败</h1>
    <p id="error-msg"></p>
    <div class="actions">
      <button type="button" onclick="window.close()">关闭</button>
      <a href="/admin/quick-add">打开设置</a>
    </div>
  </section>
</main>
<script>
(function () {
  var running = 0;

  function show(id) {
    ['loading', 'success', 'error'].forEach(function (name) {
      document.getElementById(name).classList.toggle('hidden', name !== id);
    });
  }

  function showError(message) {
    show('error');
    document.getElementById('error-msg').textContent = message || '请稍后重试';
  }

  async function run() {
    var params = new URLSearchParams(location.hash.slice(1));
    history.replaceState(null, '', '/quick-add');

    var token = params.get('token') || '';
    var url = params.get('url') || '';
    var title = params.get('title') || '';
    document.getElementById('loading-url').textContent = url;
    var requestId = ++running;
    show('loading');

    if (!token || !url) {
      showError('缺少 token 或网页地址，请重新生成快速添加书签工具。');
      return;
    }
    try {
      var response = await fetch('/api/quick-add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token: token, url: url, title: title })
      });
      var data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.detail || '添加失败');
      if (requestId !== running) return;
      show('success');
      document.getElementById('success-title').textContent = data.created ? '已添加到 iNav' : '这个网页已经收藏过了';
      document.getElementById('success-msg').textContent = data.message || '';
      document.getElementById('result-title').textContent = data.title || title || url;
      document.getElementById('result-category').textContent = data.category ? '分类：' + data.category : '';
      var aiBadge = document.getElementById('result-ai');
      if (data.ai_used) {
        aiBadge.hidden = false;
        aiBadge.textContent = '✦ AI 自动归类 · 置信度 ' + Math.round((data.ai_confidence || 0) * 100) + '%';
      } else {
        aiBadge.hidden = true;
      }
      document.getElementById('open-link').href = data.url || url;
    } catch (err) {
      if (requestId !== running) return;
      showError(err && err.message ? err.message : '网络错误，请检查 iNav 是否可访问');
    }
  }

  window.addEventListener('hashchange', run);
  run();
})();
</script>
</body>
</html>
"""


def _unique_token(db: Session) -> str:
    for _ in range(8):
        candidate = generate_api_token()
        exists = db.scalar(select(ApiToken.id).where(ApiToken.token == candidate))
        if not exists:
            return candidate
    raise HTTPException(status_code=500, detail="无法生成快速添加令牌")


def _get_or_create_token(db: Session, user: User) -> ApiToken:
    token = db.scalar(
        select(ApiToken)
        .where(ApiToken.user_id == user.id)
        .order_by(ApiToken.id.desc())
        .limit(1)
    )
    if token:
        return token
    token = ApiToken(user_id=user.id, token=_unique_token(db))
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def _serialize_token(token: ApiToken) -> dict:
    return {
        "token": token.token,
        "created_at": token.created_at.isoformat() if token.created_at else None,
        "last_used_at": token.last_used_at.isoformat() if token.last_used_at else None,
    }


@router.get("/api/admin/quick-add/token")
def read_quick_add_token(
    db: Session = Depends(get_db), user: User = Depends(require_admin)
):
    return _serialize_token(_get_or_create_token(db, user))


@router.post("/api/admin/quick-add/token/rotate")
def rotate_quick_add_token(
    db: Session = Depends(get_db), user: User = Depends(require_admin)
):
    for token in db.scalars(
        select(ApiToken).where(ApiToken.user_id == user.id)
    ).all():
        db.delete(token)
    db.flush()
    token = ApiToken(user_id=user.id, token=_unique_token(db))
    db.add(token)
    db.commit()
    db.refresh(token)
    return _serialize_token(token)


def _try_ai_category(
    db: Session,
    title: str,
    url: str,
    fallback: Category,
) -> dict | None:
    """Suggest a category for a freshly added bookmark.

    Returns ``None`` when AI is disabled, switched off for quick add, the
    fallback category is private and private links must not leave the server,
    or the model call fails/slow. Callers then keep their default category.
    """
    setting = db.get(Setting, "quick_add_ai")
    if setting is not None and str(setting.value).strip().lower() in {"false", "0", "off"}:
        return None
    if fallback.is_private and not bool(settings.ai.get("send_private_links")):
        return None
    suggestion = ai_service.try_suggest_category(
        db,
        title=title,
        url=url,
        timeout=QUICK_ADD_AI_TIMEOUT,
    )
    if not suggestion:
        return None
    return suggestion


def _try_fetch_icon(url: str) -> str:
    """Best-effort icon lookup for quick-added bookmarks; never raises."""
    try:
        _, _, icon = fetch_page_meta(url)
        return icon
    except Exception:  # noqa: BLE001 - icon is optional for quick add
        return ""


def _resolve_category(db: Session, requested_id: int | None) -> Category:
    candidates = [requested_id]
    setting = db.get(Setting, "quick_add_category_id")
    if setting and setting.value:
        try:
            candidates.append(int(setting.value))
        except ValueError:
            pass

    for category_id in candidates:
        if not category_id:
            continue
        category = db.get(Category, category_id)
        if category:
            return category

    category = db.scalar(
        select(Category)
        .where(Category.parent_id.is_(None))
        .order_by(Category.weight.desc(), Category.id.asc())
        .limit(1)
    )
    if category:
        return category

    category = Category(
        name="未分类",
        icon="fa fa-folder",
        description="快速添加的书签",
        weight=0,
        is_private=False,
    )
    db.add(category)
    db.flush()
    return category


@router.post("/api/quick-add")
def quick_add(payload: QuickAddIn, db: Session = Depends(get_db)):
    row = db.execute(
        select(ApiToken, User)
        .join(User, User.id == ApiToken.user_id)
        .where(ApiToken.token == payload.token.strip())
    ).first()
    if not row:
        raise HTTPException(status_code=401, detail="快速添加令牌无效，请在后台重新生成")
    api_token, user = row
    if not user.is_active or user.role != "admin":
        raise HTTPException(status_code=403, detail="该令牌所属账号不可用")

    url = payload.url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=400, detail="请输入有效的 http(s) 链接")

    title = (payload.title or "").strip() or parsed.netloc
    title = title[:255]
    normalized = {url.lower(), url.rstrip("/").lower()}
    existing = db.scalar(
        select(Link)
        .where(func.lower(Link.url).in_(sorted(normalized)))
        .limit(1)
    )
    now = datetime.now()
    if existing:
        api_token.last_used_at = now
        db.commit()
        category = db.get(Category, existing.category_id)
        return {
            "ok": True,
            "created": False,
            "id": existing.id,
            "title": existing.title,
            "url": existing.url,
            "category": category.name if category else "未分类",
            "category_id": existing.category_id,
            "ai_used": False,
            "message": "该网址已经在你的书签中，未重复添加。",
        }

    if ai_service.needs_title_shorten(title):
        short_title = ai_service.try_shorten_title(
            title,
            url,
            timeout=QUICK_ADD_AI_TIMEOUT,
        )
        if short_title:
            title = short_title
    icon = _try_fetch_icon(url)

    category = _resolve_category(db, payload.category_id)
    ai_suggestion = _try_ai_category(db, title, url, category)
    if ai_suggestion and ai_suggestion.get("category_id"):
        suggested = db.get(Category, ai_suggestion["category_id"])
        if suggested:
            category = suggested

    link = Link(
        category_id=category.id,
        title=title,
        url=url,
        icon=icon,
        description=(payload.description or "").strip()[:500],
        weight=0,
        is_private=bool(category.is_private),
        is_top=False,
    )
    db.add(link)
    api_token.last_used_at = now
    db.commit()
    db.refresh(link)
    logger.info("Quick-added link %s (%s) to category %s", link.id, link.url, category.id)
    return {
        "ok": True,
        "created": True,
        "id": link.id,
        "title": link.title,
        "url": link.url,
        "category": category.name,
        "category_id": category.id,
        "ai_used": bool(ai_suggestion),
        "ai_confidence": ai_suggestion.get("confidence") if ai_suggestion else None,
        "ai_reason": ai_suggestion.get("reason") if ai_suggestion else "",
        "message": "已保存到你的书签库。",
    }


@router.get("/quick-add", response_class=HTMLResponse, include_in_schema=False)
def quick_add_page():
    return HTMLResponse(QUICK_ADD_HTML)
