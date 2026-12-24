"""Pydantic schemas shared by the API routers."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Auth / users
# ---------------------------------------------------------------------------
class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserOut(ORMModel):
    id: int
    username: str
    nickname: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PasswordChangeIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class ProfileUpdateIn(BaseModel):
    nickname: Optional[str] = Field(default=None, max_length=64)
    email: Optional[str] = Field(default=None, max_length=128)


class UserCreateIn(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    nickname: str = ""
    email: str = ""
    role: str = "user"
    is_active: bool = True

    @field_validator("role")
    @classmethod
    def check_role(cls, value: str) -> str:
        if value not in {"admin", "user"}:
            raise ValueError("角色只能是 admin 或 user")
        return value

    @field_validator("username")
    @classmethod
    def check_username(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("用户名不能为空")
        return value


class UserUpdateIn(BaseModel):
    nickname: Optional[str] = Field(default=None, max_length=64)
    email: Optional[str] = Field(default=None, max_length=128)
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    icon: str = Field(default="fa fa-folder", max_length=120)
    description: str = ""
    weight: int = Field(default=0, ge=0, le=9999)
    is_private: bool = False
    parent_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("分类名称不能为空")
        return value


class CategoryUpdateIn(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    icon: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    weight: Optional[int] = Field(default=None, ge=0, le=9999)
    is_private: Optional[bool] = None
    parent_id: Optional[int] = None


class CategoryOut(ORMModel):
    id: int
    name: str
    icon: str
    description: str
    weight: int
    is_private: bool
    parent_id: Optional[int]
    created_at: datetime
    updated_at: datetime


class CategoryAdminOut(CategoryOut):
    link_count: int = 0
    parent_name: Optional[str] = None


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------
class LinkIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    url: str = Field(min_length=1, max_length=1024)
    standby_url: str = Field(default="", max_length=1024)
    icon: str = Field(default="", max_length=1024)
    description: str = ""
    category_id: int
    weight: int = Field(default=0, ge=0, le=9999)
    is_private: bool = False
    is_top: bool = False

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("标题不能为空")
        return value

    @field_validator("url", "standby_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return value
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("请输入有效的 http(s) 链接")
        return value


class LinkUpdateIn(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    url: Optional[str] = Field(default=None, min_length=1, max_length=1024)
    standby_url: Optional[str] = Field(default=None, max_length=1024)
    icon: Optional[str] = Field(default=None, max_length=1024)
    description: Optional[str] = None
    category_id: Optional[int] = None
    weight: Optional[int] = Field(default=None, ge=0, le=9999)
    is_private: Optional[bool] = None
    is_top: Optional[bool] = None

    @field_validator("url", "standby_url")
    @classmethod
    def check_url(cls, value: Optional[str]) -> Optional[str]:
        value = (value or "").strip()
        if not value:
            return value
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("请输入有效的 http(s) 链接")
        return value


class LinkOut(ORMModel):
    id: int
    category_id: int
    title: str
    url: str
    standby_url: str
    icon: str
    description: str
    weight: int
    clicks: int
    is_private: bool
    is_top: bool
    created_at: datetime
    updated_at: datetime


class LinkAdminOut(LinkOut):
    category_name: Optional[str] = None


class BatchActionIn(BaseModel):
    action: str
    ids: list[int] = Field(min_length=1)
    category_id: Optional[int] = None

    @field_validator("action")
    @classmethod
    def check_action(cls, value: str) -> str:
        allowed = {"delete", "move", "private", "public", "top", "untop"}
        if value not in allowed:
            raise ValueError("不支持的批量操作")
        return value


class FetchMetaIn(BaseModel):
    url: str = Field(min_length=1, max_length=1024)


class LinkReorderIn(BaseModel):
    category_id: int
    ids: list[int] = Field(min_length=1)


class QuickAddIn(BaseModel):
    token: str = Field(min_length=8, max_length=128)
    url: str = Field(min_length=1, max_length=1024)
    title: str = Field(default="", max_length=255)
    description: str = Field(default="", max_length=500)
    category_id: Optional[int] = None

    @field_validator("url")
    @classmethod
    def quick_url(cls, value: str) -> str:
        value = value.strip()
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("请输入有效的 http(s) 链接")
        return value


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
class SettingsUpdateIn(BaseModel):
    values: dict[str, Any]


class ImportResult(BaseModel):
    categories_created: int = 0
    links_created: int = 0
    links_skipped: int = 0
    errors: list[str] = []
