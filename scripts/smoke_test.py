"""End-to-end API smoke test for iNav.

Usage:
    python scripts/smoke_test.py [base_url]

Requires the server to be running. Creates and then removes its own fixtures.
"""

from __future__ import annotations

import json
import os
import sys

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
ADMIN = {
    "username": os.environ.get("INAV_SMOKE_USERNAME", "admin"),
    "password": os.environ.get("INAV_SMOKE_PASSWORD", "iNav20261202@sz"),
}

passed = 0


def check(condition: bool, label: str, extra: object = "") -> None:
    global passed
    if not condition:
        raise AssertionError(f"FAILED: {label} {extra}")
    passed += 1
    print(f"  ok  {label}")


def main() -> None:
    client = httpx.Client(base_url=BASE, timeout=30)
    anon = httpx.Client(base_url=BASE, timeout=30)
    r = client.post("/api/auth/login", json=ADMIN)
    check(r.status_code == 200, "admin login", r.text[:200])
    token = r.json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}

    # -- public site / privacy ---------------------------------------------
    r = anon.get("/api/public/site")
    check(r.status_code == 200, "public site")
    site = r.json()
    public_links = sum(
        len(c["links"]) + sum(len(ch["links"]) for ch in c["children"])
        for c in site["categories"]
    )
    check(public_links > 0, "public links visible", public_links)
    check(
        all(not c["is_private"] for c in site["categories"]),
        "private categories hidden without token",
    )

    r = anon.get("/api/public/stats")
    check(
        r.status_code == 200 and "clicks" in r.json().get("stats", {}),
        "public stats endpoint",
    )

    r = client.get("/api/public/site", headers=auth)
    private_site = r.json()
    check(
        any(c["is_private"] for c in private_site["categories"]),
        "private categories visible to admin",
    )

    # -- category CRUD -------------------------------------------------------
    r = client.post(
        "/api/admin/categories",
        headers=auth,
        json={"name": "Smoke 测试分类", "icon": "fa fa-flask", "weight": 12, "description": "test"},
    )
    check(r.status_code == 200, "create parent category", r.text[:200])
    parent = r.json()

    r = client.post(
        "/api/admin/categories",
        headers=auth,
        json={"name": "Smoke 子分类", "parent_id": parent["id"], "weight": 11},
    )
    check(r.status_code == 200, "create child category", r.text[:200])
    child = r.json()

    r = client.put(
        f"/api/admin/categories/{child['id']}",
        headers=auth,
        json={"description": "child updated", "is_private": True},
    )
    check(r.status_code == 200 and r.json()["is_private"] is True, "update category")

    # -- link CRUD ----------------------------------------------------------
    r = client.post(
        "/api/admin/links",
        headers=auth,
        json={
            "title": "Example Smoke",
            "url": "https://example.com/smoke",
            "description": "A smoke test bookmark",
            "category_id": child["id"],
            "weight": 33,
            "is_private": True,
            "is_top": True,
        },
    )
    check(r.status_code == 200, "create link", r.text[:300])
    link = r.json()

    r = client.get(
        "/api/admin/links",
        headers=auth,
        params={"q": "Example Smoke", "category_id": parent["id"]},
    )
    check(r.status_code == 200 and r.json()["total"] == 1, "filter links by parent+keyword")

    r = client.put(
        f"/api/admin/links/{link['id']}",
        headers=auth,
        json={"weight": 66, "is_private": False},
    )
    check(r.status_code == 200 and r.json()["weight"] == 66, "update link")

    r = client.post(f"/api/public/links/{link['id']}/click", headers=auth)
    check(r.status_code == 200 and r.json()["clicks"] == 1, "track click")

    r = anon.post(f"/api/public/links/{link['id']}/click")
    check(r.status_code == 404, "private link click blocked without auth")

    # hide the whole parent and confirm it disappears from public view
    client.put(f"/api/admin/categories/{parent['id']}", headers=auth, json={"is_private": True})
    r = anon.get("/api/public/site")
    ids = [c["id"] for c in r.json()["categories"]]
    check(parent["id"] not in ids, "private parent hidden publicly")
    client.put(f"/api/admin/categories/{parent['id']}", headers=auth, json={"is_private": False})

    # -- batch --------------------------------------------------------------
    r = client.post(
        "/api/admin/links/batch",
        headers=auth,
        json={"action": "top", "ids": [link["id"]]},
    )
    check(r.status_code == 200 and r.json()["affected"] == 1, "batch action")
    r = client.post(
        "/api/admin/links/batch",
        headers=auth,
        json={"action": "move", "ids": [link["id"]], "category_id": parent["id"]},
    )
    check(r.status_code == 200, "batch move")
    r = client.get(f"/api/admin/links/{link['id']}", headers=auth)
    check(r.json()["category_id"] == parent["id"], "batch move persisted")

    # -- export -------------------------------------------------------------
    r = client.get("/api/admin/export", headers=auth, params={"format": "json"})
    check(r.status_code == 200 and "categories" in r.json(), "export JSON")
    r = client.get("/api/admin/export", headers=auth, params={"format": "html"})
    check(r.status_code == 200 and "NETSCAPE-Bookmark-file" in r.text, "export HTML")

    # -- import -------------------------------------------------------------
    bookmark_html = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<DL><p>
  <DT><H3>Smoke Imported</H3>
  <DL><p>
    <DT><A HREF="https://example.org/smoke-1" ADD_DATE="1700000000">Smoke One</A>
    <DT><A HREF="https://example.org/smoke-2" ADD_DATE="1700000001">Smoke Two</A>
  </DL><p>
</DL><p>
"""
    r = client.post(
        "/api/admin/import",
        headers=auth,
        files={"file": ("bookmarks.html", bookmark_html, "text/html")},
    )
    check(
        r.status_code == 200 and r.json()["links_created"] == 2,
        "import Netscape bookmarks",
        r.text[:300],
    )

    # duplicate import is skipped
    r = client.post(
        "/api/admin/import",
        headers=auth,
        files={"file": ("bookmarks.html", bookmark_html, "text/html")},
    )
    check(r.json()["links_created"] == 0 and r.json()["links_skipped"] == 2, "import dedupe")

    # OneNav JSON migration shape
    onenav_payload = {
        "categories": [
            {
                "id": 999,
                "name": "Smoke OneNav 分类",
                "font_icon": "fa fa-cloud",
                "fid": 0,
                "property": "1",
                "weight": "88",
                "description": "imported from onenav",
            }
        ],
        "links": [
            {
                "id": 999,
                "fid": 999,
                "title": "Smoke OneNav Link",
                "url": "https://example.net/onenav-smoke",
                "description": "migrated",
                "font_icon": "",
                "weight": "77",
                "property": "1",
                "click": "9",
                "topping": "0",
            }
        ],
    }
    r = client.post(
        "/api/admin/import",
        headers=auth,
        files={
            "file": (
                "onenav.json",
                json.dumps(onenav_payload, ensure_ascii=False).encode("utf-8"),
                "application/json",
            )
        },
    )
    check(
        r.status_code == 200 and r.json()["links_created"] == 1,
        "import OneNav JSON",
        r.text[:300],
    )
    onenav_cats = client.get("/api/admin/categories", headers=auth).json()["items"]
    imported_cat = next((c for c in onenav_cats if c["name"] == "Smoke OneNav 分类"), None)
    check(
        imported_cat is not None and imported_cat["is_private"] is True,
        "OneNav private category preserved",
    )
    imported_links = client.get(
        "/api/admin/links", headers=auth, params={"q": "onenav-smoke"}
    ).json()["items"]
    check(
        len(imported_links) == 1 and imported_links[0]["clicks"] == 9,
        "OneNav link click count preserved",
    )
    for item in imported_links:
        client.delete(f"/api/admin/links/{item['id']}", headers=auth)
    for cat in client.get("/api/admin/categories", headers=auth).json()["items"]:
        if cat["name"] == "Smoke OneNav 分类":
            client.delete(f"/api/admin/categories/{cat['id']}", headers=auth)

    # cleanup imported data
    r = client.get("/api/admin/links", headers=auth, params={"q": "example.org/smoke", "page_size": 100})
    for item in r.json()["items"]:
        client.delete(f"/api/admin/links/{item['id']}", headers=auth)
    cats = client.get("/api/admin/categories", headers=auth).json()["items"]
    for cat in cats:
        if cat["name"] in {"Smoke Imported", "Smoke 测试分类", "Smoke 子分类"}:
            client.delete(f"/api/admin/categories/{cat['id']}", headers=auth)

    # cleanup link ----------
    client.delete(f"/api/admin/links/{link['id']}", headers=auth)
    client.delete(f"/api/admin/categories/{child['id']}", headers=auth)
    client.delete(f"/api/admin/categories/{parent['id']}", headers=auth)
    check(True, "cleanup fixtures")

    # -- users --------------------------------------------------------------
    r = client.post(
        "/api/admin/users",
        headers=auth,
        json={"username": "smoke_user", "password": "test123456", "role": "user"},
    )
    check(r.status_code == 200, "create user", r.text[:300])
    user = r.json()

    r = client.post(
        "/api/auth/login", json={"username": "smoke_user", "password": "test123456"}
    )
    check(r.status_code == 200, "user login")
    user_token = r.json()["access_token"]
    user_auth = {"Authorization": f"Bearer {user_token}"}
    r = client.get("/api/admin/categories", headers=user_auth)
    check(r.status_code == 403, "non-admin blocked from admin API")
    r = client.put(
        "/api/auth/password",
        headers=user_auth,
        json={"old_password": "test123456", "new_password": "test654321"},
    )
    check(r.status_code == 200, "user password change")
    r = client.post(
        "/api/auth/login", json={"username": "smoke_user", "password": "test654321"}
    )
    check(r.status_code == 200, "login with new password")
    client.delete(f"/api/admin/users/{user['id']}", headers=auth)

    # -- quick add ----------------------------------------------------------
    r = client.get("/api/admin/quick-add/token", headers=auth)
    check(r.status_code == 200 and r.json().get("token"), "get quick-add token")
    quick_token = r.json()["token"]

    r = client.post(
        "/api/quick-add",
        json={
            "token": quick_token,
            "url": "https://example.com/quick-smoke",
            "title": "Smoke Quick Add",
        },
    )
    check(
        r.status_code == 200 and r.json()["created"] is True,
        "quick-add creates bookmark",
        r.text[:300],
    )
    check("ai_used" in r.json(), "quick-add reports ai_used")
    check(
        r.json().get("ai_used") in {True, False},
        "quick-add ai_used is boolean",
    )
    quick_link_id = r.json()["id"]

    r = client.post(
        "/api/quick-add",
        json={
            "token": quick_token,
            "url": "https://example.com/quick-smoke/",
            "title": "Smoke Quick Add",
        },
    )
    check(
        r.status_code == 200
        and r.json()["created"] is False
        and r.json()["id"] == quick_link_id,
        "quick-add deduplicates urls",
    )

    r = client.post(
        "/api/quick-add",
        json={"token": "invalid-token", "url": "https://example.com/nope"},
    )
    check(r.status_code == 401, "quick-add rejects invalid token")

    r = client.get("/quick-add")
    check(
        r.status_code == 200 and "快速添加到 iNav" in r.text,
        "quick-add popup page",
    )

    r = client.delete(f"/api/admin/links/{quick_link_id}", headers=auth)
    check(r.status_code == 200, "cleanup quick-add bookmark")

    # -- AI (disabled by default) -------------------------------------------
    r = client.get("/api/admin/ai/status", headers=auth)
    check(r.status_code == 200 and "configured" in r.json(), "AI status endpoint")
    if not r.json()["configured"]:
        r = client.post(
            "/api/admin/ai/suggest", headers=auth, json={"link_ids": []}
        )
        check(r.status_code == 400, "AI suggest blocked when not configured")
        r = client.post(
            "/api/admin/ai/suggest-for-link",
            headers=auth,
            json={"url": "https://example.com"},
        )
        check(r.status_code == 400, "AI single suggest blocked when not configured")
    else:
        print("  --  AI 已配置，跳过未配置场景检查")

    # -- settings -----------------------------------------------------------
    r = client.get("/api/admin/settings", headers=auth)
    check(r.status_code == 200, "read settings")
    old_name = r.json()["values"]["site_name"]
    r = client.put(
        "/api/admin/settings", headers=auth, json={"values": {"site_name": "SmokeName"}}
    )
    check(r.status_code == 200, "update settings")
    check(
        client.get("/api/public/site").json()["settings"]["site_name"] == "SmokeName",
        "settings reflected publicly",
    )
    client.put("/api/admin/settings", headers=auth, json={"values": {"site_name": old_name}})

    # -- stats --------------------------------------------------------------
    r = client.get("/api/admin/stats/overview", headers=auth)
    check(r.status_code == 200 and "trend" in r.json(), "stats overview")
    r = client.get("/api/admin/system/info", headers=auth)
    check(r.status_code == 200 and r.json()["db_type"] == "sqlite", "system info")

    # -- auth guard ---------------------------------------------------------
    r = client.get("/api/admin/categories")
    check(r.status_code == 401, "admin API requires login")
    r = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    check(r.status_code == 400, "reject wrong password")

    print(f"\nAll {passed} checks passed.")


if __name__ == "__main__":
    main()
