"""Admin category management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import Category, Link, User
from ..schemas import CategoryAdminOut, CategoryIn, CategoryUpdateIn

router = APIRouter(prefix="/api/admin/categories", tags=["admin-categories"])


def _check_parent(db: Session, parent_id: int | None, category_id: int | None = None) -> None:
    if parent_id is None:
        return
    parent = db.get(Category, parent_id)
    if not parent:
        raise HTTPException(status_code=400, detail="父级分类不存在")
    if category_id and parent_id == category_id:
        raise HTTPException(status_code=400, detail="不能将分类设置为自身的父级")
    if parent.parent_id is not None:
        raise HTTPException(status_code=400, detail="最多支持两级分类")
    if category_id:
        has_children = db.scalar(
            select(func.count(Category.id)).where(Category.parent_id == category_id)
        )
        if has_children:
            raise HTTPException(status_code=400, detail="该分类下存在子分类，不能移动为子分类")


def _to_admin_out(category: Category, link_count: int, parent_name: str | None) -> dict:
    data = CategoryAdminOut.model_validate(category).model_dump()
    data["link_count"] = link_count
    data["parent_name"] = parent_name
    return data


@router.get("")
def list_categories(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    categories = db.scalars(
        select(Category).order_by(Category.weight.desc(), Category.id.asc())
    ).all()
    counts = dict(
        db.execute(select(Link.category_id, func.count(Link.id)).group_by(Link.category_id)).all()
    )
    names = {category.id: category.name for category in categories}
    return {
        "items": [
            _to_admin_out(
                category,
                int(counts.get(category.id, 0)),
                names.get(category.parent_id) if category.parent_id else None,
            )
            for category in categories
        ],
        "total_links": int(sum(counts.values())),
    }


@router.post("", response_model=CategoryAdminOut)
def create_category(
    payload: CategoryIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    _check_parent(db, payload.parent_id)
    category = Category(
        name=payload.name,
        icon=payload.icon or "fa fa-folder",
        description=payload.description,
        weight=payload.weight,
        is_private=payload.is_private,
        parent_id=payload.parent_id,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return _to_admin_out(category, 0, category.parent.name if category.parent else None)


@router.put("/{category_id}", response_model=CategoryAdminOut)
def update_category(
    category_id: int,
    payload: CategoryUpdateIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    data = payload.model_dump(exclude_unset=True)
    if "parent_id" in data:
        _check_parent(db, data["parent_id"], category_id)
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="分类名称不能为空")
        category.name = name
    for field in ("icon", "description", "weight", "is_private"):
        if field in data and data[field] is not None:
            setattr(category, field, data[field])
    if "parent_id" in data:
        category.parent_id = data["parent_id"]
    if not category.icon:
        category.icon = "fa fa-folder"
    db.commit()
    db.refresh(category)
    link_count = int(
        db.scalar(select(func.count(Link.id)).where(Link.category_id == category.id)) or 0
    )
    return _to_admin_out(
        category, link_count, category.parent.name if category.parent else None
    )


@router.delete("/{category_id}")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    child_count = int(
        db.scalar(select(func.count(Category.id)).where(Category.parent_id == category_id)) or 0
    )
    if child_count:
        raise HTTPException(status_code=400, detail="请先删除该分类下的子分类")
    link_count = int(
        db.scalar(select(func.count(Link.id)).where(Link.category_id == category_id)) or 0
    )
    if link_count:
        raise HTTPException(
            status_code=400,
            detail=f"该分类下还有 {link_count} 个链接，请先移动或删除这些链接",
        )
    db.delete(category)
    db.commit()
    return {"ok": True}
