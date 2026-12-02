"""Admin site settings endpoints."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..defaults import DEFAULT_SETTINGS, HEADER_STYLES, SEARCH_ENGINES
from ..deps import require_admin
from ..models import Setting, User
from ..schemas import SettingsUpdateIn

router = APIRouter(prefix="/api/admin/settings", tags=["admin-settings"])

_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_MAX_LENGTH = 5000


def _all_settings(db: Session) -> dict[str, str]:
    values = dict(DEFAULT_SETTINGS)
    for row in db.scalars(select(Setting)).all():
        values[row.key] = row.value
    return values


def _normalize(key: str, value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    text = "" if value is None else str(value)
    if len(text) > _MAX_LENGTH:
        raise HTTPException(status_code=400, detail=f"设置项 {key} 内容过长")
    if key == "theme_color" and not _COLOR_RE.match(text):
        raise HTTPException(status_code=400, detail="主题色必须是 #RRGGBB 格式")
    if key == "search_engine" and text not in SEARCH_ENGINES:
        raise HTTPException(status_code=400, detail="不支持的搜索引擎")
    if key == "header_style" and text not in HEADER_STYLES:
        raise HTTPException(status_code=400, detail="不支持的头部样式")
    if key in {"weather_lat", "weather_lon"}:
        try:
            number = float(text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="经纬度必须是数字") from exc
        if key == "weather_lat" and not -90 <= number <= 90:
            raise HTTPException(status_code=400, detail="纬度范围是 -90 ~ 90")
        if key == "weather_lon" and not -180 <= number <= 180:
            raise HTTPException(status_code=400, detail="经度范围是 -180 ~ 180")
    if key in {"weather_enabled", "show_stats"}:
        if text.lower() not in {"true", "false", "1", "0"}:
            raise HTTPException(status_code=400, detail=f"设置项 {key} 必须是布尔值")
        text = "true" if text.lower() in {"true", "1"} else "false"
    return text


@router.get("")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return {
        "values": _all_settings(db),
        "search_engines": SEARCH_ENGINES,
        "header_styles": list(HEADER_STYLES),
        "defaults": DEFAULT_SETTINGS,
    }


@router.put("")
def update_settings(
    payload: SettingsUpdateIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    unknown = [key for key in payload.values if key not in DEFAULT_SETTINGS]
    if unknown:
        raise HTTPException(status_code=400, detail=f"未知设置项：{', '.join(unknown)}")

    normalized = {key: _normalize(key, value) for key, value in payload.values.items()}
    existing = {row.key: row for row in db.scalars(select(Setting)).all()}
    for key, value in normalized.items():
        row = existing.get(key)
        if row:
            row.value = value
        else:
            db.add(Setting(key=key, value=value))
    db.commit()
    return {"ok": True, "values": _all_settings(db)}
