"""Default settings and shared constants."""

from __future__ import annotations

DEFAULT_SETTINGS: dict[str, str] = {
    "site_name": "iNav",
    "site_subtitle": "书签管理",
    "site_description": "一款简洁优雅的书签（导航）管理系统，集中管理你的常用网站。",
    "site_keywords": "iNav,书签,导航,书签管理,个人导航",
    "logo_text": "iNav",
    "footer_text": "Powered by iNav · FastAPI + Vue",
    "icp": "",
    "announcement": "",
    "search_engine": "baidu",
    "theme_color": "#1E9FFF",
    "header_style": "midnight",
    "weather_enabled": "true",
    "weather_city": "上海",
    "weather_lat": "31.2304",
    "weather_lon": "121.4737",
    "show_stats": "true",
    "home_title": "我的书签，一处部署，随处访问",
    "quick_add_category_id": "",
    "quick_add_ai": "true",
}

PUBLIC_SETTING_KEYS: tuple[str, ...] = tuple(DEFAULT_SETTINGS.keys())

SEARCH_ENGINES: dict[str, dict[str, str]] = {
    "baidu": {"name": "百度", "url": "https://www.baidu.com/s?wd={q}"},
    "bing": {"name": "必应", "url": "https://www.bing.com/search?q={q}"},
    "google": {"name": "Google", "url": "https://www.google.com/search?q={q}"},
    "sogou": {"name": "搜狗", "url": "https://www.sogou.com/web?query={q}"},
    "360": {"name": "360", "url": "https://www.so.com/s?q={q}"},
}

HEADER_STYLES: tuple[str, ...] = ("midnight", "ocean", "forest", "sunset", "plum")


def public_settings(values: dict[str, str]) -> dict[str, str]:
    return {key: values.get(key, DEFAULT_SETTINGS.get(key, "")) for key in PUBLIC_SETTING_KEYS}
