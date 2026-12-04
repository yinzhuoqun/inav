# iNav 部署文档

> 环境：Alibaba Cloud Linux 3 (Soaring Falcon) + systemd + Caddy（Docker 容器）
> 域名：`nav.zhuoqun.zone`　项目目录：`/opt/i-nav`

## 架构

```
浏览器
  │  HTTPS 443
  ▼
Caddy（Docker 容器）
  ├─ /、/assets/*、前端路由  → 宿主机 /opt/i-nav/frontend/dist（静态文件）
  ├─ /api/*                  → 127.0.0.1:8000（FastAPI）
  └─ /quick-add              → 127.0.0.1:8000（后端渲染的扫码添加页）
                                    │
                                    ▼
                              systemd: inav.service
                              uvicorn + Python 3.12（uv 管理）
```

关键点：**Caddy 跑在容器里，必须把宿主机的 `frontend/dist` 用 bind mount 挂进容器**，否则容器内看不到文件，表现为静态页面全部 404。

---

## 1. 前置条件

- DNS：`nav.zhuoqun.zone` A 记录指向服务器公网 IP（本项目为 `120.24.68.193`）
- 阿里云安全组只放行 `22/80/443`，不要对外暴露 8000
- 项目代码已放在 `/opt/i-nav`，数据目录已创建：

```bash
mkdir -p /opt/i-nav/data
```

---

## 2. 后端环境（Python 3.12 + uv）

Alinux 3 自带 Python 3.6，直接用会装不上 FastAPI（`fastapi>=0.115` 要求 Python ≥ 3.8）。用 uv 安装独立 Python 3.12，不动系统 Python。

```bash
cd /opt/i-nav

# 1. 安装 uv（装到 /root/.local/bin）
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.bashrc
uv --version

# 2. uv 管理的 Python 放到 /opt，避免依赖 /root 家目录
echo 'export UV_PYTHON_INSTALL_DIR=/opt/uv-python' > /etc/profile.d/uv.sh
source /etc/profile.d/uv.sh
uv python install 3.12
uv python list | grep 3.12

# 3. 创建虚拟环境（目录必须是 .venv，和 systemd unit 一致）
rm -rf .venv
uv venv --python 3.12 .venv

# 4. 安装依赖（国内用阿里云镜像）
uv pip install -r requirements.txt \
  --python .venv/bin/python \
  --index-url https://mirrors.aliyun.com/pypi/simple/

# 5. 验证
.venv/bin/python -V
readlink -f .venv/bin/python    # 应为 /opt/uv-python/.../bin/python3.12
.venv/bin/python -c "import fastapi, uvicorn, sqlalchemy, yaml, jwt, pymysql, httpx, multipart; print('deps ok')"
```

说明：

- `uv venv` 默认不带 pip，后续统一用 `uv pip ... --python .venv/bin/python`。
- 想保留 pip 就重建时加 `--seed`：`uv venv --python 3.12 --seed .venv`。
- 下载 Python 超时时可配代理，或临时 `export UV_HTTP_TIMEOUT=300`。

### 2.1 配置文件

```bash
cd /opt/i-nav
cp config.yaml.example config.yaml
vi config.yaml
```

必须检查的项：

| 配置项 | 说明 |
| --- | --- |
| `security.secret_key` | 改成随机长串，不要用示例值（`openssl rand -hex 32`） |
| `admin.password` | 首次建库时的管理员密码，之后改配置不会覆盖已有密码 |
| `database.type` | `sqlite`（默认）或 `mysql` |
| `database.sqlite.path` | `data/inav.db`，相对项目根目录解析，位于 `ReadWritePaths` 内 |
| `app.host` | Caddy 与本机同机时可改为 `127.0.0.1`，默认 `0.0.0.0` |
| `seed_demo` | 生产想要空白站点就设为 `false`（仅首次建库生效） |

### 2.2 手动验证启动

```bash
cd /opt/i-nav
.venv/bin/python run.py
# 另开终端：
curl http://127.0.0.1:8000/api/health
# 返回 {"status":"ok","app":"iNav",...} 即正常，Ctrl+C 退出
```

---

## 3. 前端构建

Vite 6 需要 Node 18+。Alinux 3 安装：

```bash
dnf module list nodejs
dnf module enable -y nodejs:20     # 没有 20 就用 nodejs:18
dnf install -y nodejs
node -v
```

构建：

```bash
cd /opt/i-nav/frontend
npm install --registry=https://registry.npmmirror.com
npm run build
ls -la dist        # 应包含 index.html、assets/、favicon.svg 等
```

构建产物不需要拷贝，Caddy 直接读 `dist`。

---

## 4. systemd 服务

创建 `/etc/systemd/system/inav.service`：

```ini
[Unit]
Description=iNav bookmark navigation service (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=/opt/i-nav/

Environment=PYTHONUNBUFFERED=1
Environment=PYTHONDONTWRITEBYTECODE=1

ExecStart="/opt/i-nav/.venv/bin/python" "/opt/i-nav/run.py"

Restart=on-failure
RestartSec=5
TimeoutStopSec=30
KillSignal=SIGINT

StandardOutput=journal
StandardError=journal
SyslogIdentifier=inav

# --- Hardening ---
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/i-nav/data

[Install]
WantedBy=multi-user.target
```

要点：

- `ReadWritePaths=/opt/i-nav/data` 指向的目录**必须已存在**，否则 systemd 挂载命名空间失败（`status=226/NAMESPACE`）。
- 如需改成专用用户（如 `inav`），修改 `User`/`Group` 后执行 `chown -R inav:inav /opt/i-nav/data`，并用该用户重建 `.venv`（或保证其可读可执行）。
- Alinux 3 的 systemd 为 239，`ProtectSystem=strict`、`ReadWritePaths` 均生效。

### 4.1 启动与自查

```bash
/opt/i-nav/.venv/bin/python /opt/i-nav/run.py      # 先手动跑一次，排除依赖/配置问题
sudo systemctl daemon-reload
sudo systemctl enable --now inav
systemctl status inav
journalctl -u inav -f
curl http://127.0.0.1:8000/api/health              # 应返回 {"status":"ok",...}
```

> 手动运行确认没问题后按 `Ctrl+C` 退出；如果服务已在运行，先 `systemctl stop inav`，否则 8000 端口冲突。

---

## 5. Caddy（Docker 容器）

### 5.1 挂载前端产物

在启动 Caddy 的 compose 文件 / `docker run` 参数中增加一条 bind mount，宿主机与容器路径保持一致，这样 Caddyfile 不用改路径：

```yaml
services:
  caddy:
    volumes:
      - /root/homepage/Caddyfile:/etc/caddy/Caddyfile:ro
      - /opt/i-nav/frontend/dist:/opt/i-nav/frontend/dist:ro   # 新增
      - caddy_data:/data
      - caddy_config:/config
```

宿主机目录不存在或未挂载时，容器内请求静态文件会返回 **404**。

### 5.2 Caddyfile

在现有 Caddyfile 末尾追加：

```caddyfile
nav.zhuoqun.zone {
	encode zstd gzip
	root * /opt/i-nav/frontend/dist

	# 前端所有接口请求都走 /api/*
	handle /api/* {
		reverse_proxy 127.0.0.1:8000
	}

	# 后端渲染的快捷添加页（不在 /api 下）
	handle /quick-add {
		reverse_proxy 127.0.0.1:8000
	}

	# 可选：保留 FastAPI 文档，不需要可删除
	handle /docs* {
		reverse_proxy 127.0.0.1:8000
	}
	handle /openapi.json {
		reverse_proxy 127.0.0.1:8000
	}

	# 静态文件 + SPA 路由回退（/admin/login 等刷新不会 404）
	handle {
		try_files {path} /index.html
		file_server {
			hide .git .env .env.local
		}
	}

	# 前端文件名带 hash 也可直接用 no-cache，保持一致策略
	@nocache path *.html *.js *.css *.json
	header @nocache Cache-Control "no-cache"
}
```

### 5.3 权限与 SELinux

挂载后如果返回 **403**，是容器内用户读不到文件：

```bash
docker exec <caddy容器名> id
chmod o+rx /opt/i-nav /opt/i-nav/frontend /opt/i-nav/frontend/dist
find /opt/i-nav/frontend/dist -type f -exec chmod o+r {} +
```

`getenforce` 为 `Enforcing` 时，挂载需要加 SELinux 标签：`:ro,z`。

### 5.4 重载

```bash
docker exec <caddy容器名> caddy reload --config /etc/caddy/Caddyfile
# 或
docker restart <caddy容器名>
```

只改前端文件不需要 reload Caddy（`file_server` 每次请求读磁盘）。

---

## 6. 验证清单

```bash
# 域名 / 证书 / 静态首页
curl -I https://nav.zhuoqun.zone/
# 后端接口
curl https://nav.zhuoqun.zone/api/health
# 快捷添加页
curl -o /dev/null -w '%{http_code}\n' https://nav.zhuoqun.zone/quick-add
```

浏览器访问：

- 前台：`https://nav.zhuoqun.zone/`
- 后台：`https://nav.zhuoqun.zone/admin/login`

首次登录后：修改管理员密码；确认 `config.yaml` 的 `security.secret_key` 不是示例值。

---

## 7. 常见问题

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 首页 404、`/api/health` 正常 | Caddy 容器内看不到 `dist` | 加 bind mount（见 5.1），重建容器 |
| 首页 403 | 容器用户无读权限 / SELinux | `chmod o+rx`，挂载加 `:ro,z` |
| 502 Bad Gateway | 后端没起或端口不对 | `systemctl status inav`、`ss -lntp \| grep 8000` |
| TLS 证书失败 | DNS 未生效 / 80、443 被挡 | 检查 A 记录和安全组，`docker logs <caddy>` |
| 日志出现 `POST /api/graphql 405` | 公网扫描器探测漏洞 | 正常现象，忽略即可 |
| `pip/uv 找不到 fastapi>=0.115` | Python 版本太低（3.6） | 用 uv 安装 3.12 并重建 venv |
| uv 报 `Failed to set up mount namespacing` | `data` 目录不存在 | `mkdir -p /opt/i-nav/data` |

关于 8000 端口：日志里出现真实公网 IP 不一定代表 8000 暴露，uvicorn 默认启用 `proxy_headers`，会从 Caddy 的 `X-Forwarded-For` 还原客户端 IP。确认方法：

```bash
ss -lntp | grep 8000
```

安全组不放行 8000 即可；也可把 `config.yaml` 的 `app.host` 改为 `127.0.0.1`。

---

## 8. 日常维护

### 更新代码

```bash
cd /opt/i-nav
git pull

# requirements.txt 有变化时
uv pip install -r requirements.txt \
  --python .venv/bin/python \
  --index-url https://mirrors.aliyun.com/pypi/simple/

# package.json 有变化时
cd frontend && npm install --registry=https://registry.npmmirror.com

# 重新构建前端
npm run build

systemctl restart inav
```

### 修改配置

改 `/opt/i-nav/config.yaml` 后重启后端：

```bash
systemctl restart inav
```

### 备份数据库（SQLite）

先停服务再拷，避免 WAL 不一致：

```bash
systemctl stop inav
cp /opt/i-nav/data/inav.db /opt/i-nav/data/inav.db.bak-$(date +%F)
systemctl start inav
```

### 日志

```bash
journalctl -u inav -f          # 后端
docker logs -f <caddy容器名>    # Caddy
```
