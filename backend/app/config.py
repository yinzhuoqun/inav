"""Configuration loader for iNav.

All runtime configuration lives in ``config.yaml`` at the project root.
The path can be overridden with the ``INAV_CONFIG`` environment variable.
"""

from __future__ import annotations

import copy
import os
import secrets
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULTS: dict[str, Any] = {
    "app": {
        "name": "iNav",
        "host": "0.0.0.0",
        "port": 8000,
        "debug": False,
        "cors_origins": ["http://localhost:5173", "http://127.0.0.1:5173"],
    },
    "database": {
        "type": "sqlite",
        "sqlite": {"path": "data/inav.db"},
        "mysql": {
            "host": "127.0.0.1",
            "port": 3306,
            "user": "root",
            "password": "",
            "database": "inav",
            "charset": "utf8mb4",
            "pool_size": 10,
            "max_overflow": 20,
        },
    },
    "security": {
        "secret_key": "",
        "access_token_expire_minutes": 720,
    },
    "admin": {
        "username": "admin",
        "password": "admin",
        "nickname": "管理员",
        "email": "",
    },
    "ai": {
        "enabled": False,
        "base_url": "https://api.deepseek.com/v1",
        "api_key": "",
        "model": "deepseek-chat",
        "timeout": 60,
        "batch_size": 15,
        "send_private_links": False,
        "shorten_titles": True,
    },
    "seed_demo": True,
}


def _deep_merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class Settings:
    def __init__(self, config_path: Path | None = None) -> None:
        raw_path = config_path or os.environ.get("INAV_CONFIG") or (PROJECT_ROOT / "config.yaml")
        path = Path(raw_path)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        self.config_path = path

        file_data: dict[str, Any] = {}
        if path.exists():
            with path.open("r", encoding="utf-8") as fh:
                file_data = yaml.safe_load(fh) or {}
        self.raw = _deep_merge(DEFAULTS, file_data)

        env_secret = os.environ.get("INAV_SECRET_KEY")
        if env_secret:
            self.raw["security"]["secret_key"] = env_secret
        env_db_type = os.environ.get("INAV_DB_TYPE")
        if env_db_type:
            self.raw["database"]["type"] = env_db_type

        # Optional MySQL overrides (handy for Docker / systemd / CI).
        mysql_env = {
            "INAV_DB_HOST": ("host", str),
            "INAV_DB_PORT": ("port", int),
            "INAV_DB_USER": ("user", str),
            "INAV_DB_PASSWORD": ("password", str),
            "INAV_DB_NAME": ("database", str),
            "INAV_DB_CHARSET": ("charset", str),
        }
        for env_name, (key, caster) in mysql_env.items():
            value = os.environ.get(env_name)
            if value is not None and value != "":
                self.raw["database"]["mysql"][key] = caster(value)

        env_admin_user = os.environ.get("INAV_ADMIN_USERNAME")
        if env_admin_user:
            self.raw["admin"]["username"] = env_admin_user
        env_admin_password = os.environ.get("INAV_ADMIN_PASSWORD")
        if env_admin_password:
            self.raw["admin"]["password"] = env_admin_password
        env_admin_nickname = os.environ.get("INAV_ADMIN_NICKNAME")
        if env_admin_nickname:
            self.raw["admin"]["nickname"] = env_admin_nickname

        # AI overrides: keep the key out of files in container deployments.
        if os.environ.get("INAV_AI_ENABLED"):
            self.raw["ai"]["enabled"] = os.environ["INAV_AI_ENABLED"].strip().lower() in {
                "1",
                "true",
                "yes",
                "on",
            }
        for env_name, key in (
            ("INAV_AI_BASE_URL", "base_url"),
            ("INAV_AI_API_KEY", "api_key"),
            ("INAV_AI_MODEL", "model"),
        ):
            value = os.environ.get(env_name)
            if value:
                self.raw["ai"][key] = value

        self.project_root = PROJECT_ROOT
        self.data_dir = PROJECT_ROOT / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if not self.raw["security"].get("secret_key"):
            # Stable per-installation fallback so restarting does not invalidate
            # every token. Persisting it into config.yaml is recommended.
            self.raw["security"]["secret_key"] = "inav-" + secrets.token_hex(24)

    # -- convenient accessors -------------------------------------------------
    @property
    def app(self) -> dict[str, Any]:
        return self.raw["app"]

    @property
    def database(self) -> dict[str, Any]:
        return self.raw["database"]

    @property
    def db_type(self) -> str:
        value = str(self.database.get("type", "sqlite")).lower()
        if value not in {"sqlite", "mysql"}:
            raise ValueError("database.type must be 'sqlite' or 'mysql'")
        return value

    @property
    def secret_key(self) -> str:
        return str(self.raw["security"]["secret_key"])

    @property
    def token_expire_minutes(self) -> int:
        return int(self.raw["security"].get("access_token_expire_minutes", 720))

    @property
    def admin(self) -> dict[str, Any]:
        return self.raw["admin"]

    @property
    def ai(self) -> dict[str, Any]:
        return self.raw.get("ai", {})

    @property
    def seed_demo(self) -> bool:
        return bool(self.raw.get("seed_demo", True))

    @property
    def sqlite_path(self) -> Path:
        raw = str(self.database.get("sqlite", {}).get("path", "data/inav.db"))
        path = Path(raw)
        if not path.is_absolute():
            path = (PROJECT_ROOT / path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def mysql(self) -> dict[str, Any]:
        return self.database.get("mysql", {})

    @property
    def database_url(self) -> str:
        if self.db_type == "mysql":
            cfg = self.mysql
            user = quote_plus(str(cfg.get("user", "root")))
            password = quote_plus(str(cfg.get("password", "")))
            host = cfg.get("host", "127.0.0.1")
            port = int(cfg.get("port", 3306))
            dbname = str(cfg.get("database", "inav"))
            charset = cfg.get("charset", "utf8mb4")
            return f"mysql+pymysql://{user}:{password}@{host}:{port}/{dbname}?charset={charset}"
        return f"sqlite:///{self.sqlite_path.as_posix()}"

    @property
    def frontend_dist(self) -> Path:
        return PROJECT_ROOT / "frontend" / "dist"


settings = Settings()
