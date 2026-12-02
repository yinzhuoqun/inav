"""iNav API routers."""

from . import (
    admin_categories,
    admin_links,
    admin_settings,
    admin_transfer,
    admin_users,
    auth,
    public,
    quick_add,
    stats,
)

__all__ = [
    "auth",
    "public",
    "quick_add",
    "stats",
    "admin_categories",
    "admin_links",
    "admin_users",
    "admin_settings",
    "admin_transfer",
]
