"""iNav API routers."""

from . import (
    admin_categories,
    admin_links,
    admin_settings,
    admin_transfer,
    admin_users,
    ai,
    auth,
    public,
    quick_add,
    stats,
)

__all__ = [
    "auth",
    "public",
    "quick_add",
    "ai",
    "stats",
    "admin_categories",
    "admin_links",
    "admin_users",
    "admin_settings",
    "admin_transfer",
]
