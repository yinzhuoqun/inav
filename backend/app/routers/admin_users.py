"""Admin user management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import User
from ..schemas import UserCreateIn, UserOut, UserUpdateIn
from ..security import hash_password

router = APIRouter(prefix="/api/admin/users", tags=["admin-users"])


def _active_admin_count(db: Session, exclude_id: int | None = None) -> int:
    stmt = select(func.count(User.id)).where(
        User.role == "admin", User.is_active.is_(True)
    )
    if exclude_id:
        stmt = stmt.where(User.id != exclude_id)
    return int(db.scalar(stmt) or 0)


@router.get("")
def list_users(
    q: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    conditions = []
    if q.strip():
        keyword = f"%{q.strip()}%"
        conditions.append(
            or_(
                User.username.ilike(keyword),
                User.nickname.ilike(keyword),
                User.email.ilike(keyword),
            )
        )
    total = int(db.scalar(select(func.count(User.id)).where(*conditions)) or 0)
    users = db.scalars(
        select(User)
        .where(*conditions)
        .order_by(User.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    admins = int(db.scalar(select(func.count(User.id)).where(User.role == "admin")) or 0)
    active = int(
        db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    )
    disabled = int(
        db.scalar(select(func.count(User.id)).where(User.is_active.is_(False))) or 0
    )
    return {
        "items": [UserOut.model_validate(user).model_dump(mode="json") for user in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "summary": {"admins": admins, "active": active, "disabled": disabled},
    }


@router.post("", response_model=UserOut)
def create_user(
    payload: UserCreateIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    username = payload.username.strip()
    if db.scalar(select(User.id).where(User.username == username)):
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(
        username=username,
        password_hash=hash_password(payload.password),
        nickname=payload.nickname.strip(),
        email=payload.email.strip(),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    data = payload.model_dump(exclude_unset=True)
    if user.id == current.id:
        if data.get("is_active") is False:
            raise HTTPException(status_code=400, detail="不能禁用当前登录的账号")
        if data.get("role") == "user":
            raise HTTPException(status_code=400, detail="不能取消自己的管理员权限")
    if user.role == "admin" and (
        data.get("role") == "user" or data.get("is_active") is False
    ):
        if _active_admin_count(db, exclude_id=user.id) == 0:
            raise HTTPException(status_code=400, detail="至少需要保留一个可用的管理员")

    if "nickname" in data and data["nickname"] is not None:
        user.nickname = data["nickname"].strip()
    if "email" in data and data["email"] is not None:
        user.email = data["email"].strip()
    if data.get("role") in {"admin", "user"}:
        user.role = data["role"]
    if data.get("is_active") is not None:
        user.is_active = bool(data["is_active"])
    if data.get("password"):
        user.password_hash = hash_password(data["password"])
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录的账号")
    if user.role == "admin" and _active_admin_count(db, exclude_id=user.id) == 0:
        raise HTTPException(status_code=400, detail="至少需要保留一个可用的管理员")
    db.delete(user)
    db.commit()
    return {"ok": True}
