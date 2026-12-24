# iNav · 书签导航

一个参考 [OneNav](https://www.onenav.top/) 使用体验重新实现的**自托管书签（导航）管理系统**。前端 Vue 3，后端 FastAPI，数据通过 SQLAlchemy 持久化，默认 SQLite，改一行配置即可切换到 MySQL 8.0。

首页保留了参考站点的布局：左侧分类栏、顶部搜索 / 时钟 / 天气卡片、按分类分组的书签卡片；同时增加了侧边栏收起、深色 / 浅色模式、浏览器快速添加和移动端适配。后台提供概览、分类、链接、用户、导入导出与站点设置。

## 界面预览

### 桌面端

| 浅色模式 | 深色模式 |
| --- | --- |
| ![iNav 浅色首页](docs/screenshots/home.png) | ![iNav 深色首页](docs/screenshots/dark-home.png) |

> 截图中的主题色、天气城市来自站点设置，可在后台自由修改。

### 移动端

| 浅色模式 | 深色模式 |
| --- | --- |
| ![iNav 移动端浅色](docs/screenshots/mobile-home.png) | ![iNav 移动端深色](docs/screenshots/mobile-dark.png) |

### 管理后台

![iNav 后台概览](docs/screenshots/dashboard.png)

---

## 功能一览

### 前台
- 两级分类侧边栏，支持图标、权重排序与子分类展开
- 左侧栏可收起为图标栏，收起状态会本地记忆
- 支持深色 / 浅色模式，手动切换并本地记忆，首次访问跟随系统主题，深色模式使用独立的悬停配色
- 站内实时搜索（标题 / 网址 / 描述），回车调用百度 / 必应 / Google 等搜索引擎
- 实时时钟、农历、星期与 Open-Meteo 天气卡片（无 Key，失败自动降级为站点数据）
- 天气城市支持浏览器自动定位与城市搜索，自动填充经纬度
- 书签卡片：自动获取高清 favicon、悬停动效、自定义悬停提示浮层（标题 + 完整描述）、过长标题悬停自动滚动、置顶标记、私密标记
- 管理员登录后可在首页右键编辑书签（复用后台编辑抽屉），并支持分类内拖拽调整顺序（搜索筛选时禁用）
- 私密分类 / 私密链接仅登录管理员可见
- 点击统计、访问统计、今日数据，点击后计数即时更新，切回页面自动同步
- 完整移动端适配（抽屉菜单、响应式卡片）
- 站点名称、副标题、主题色、头部风格、公告、页脚、备案号均可在后台修改

### 后台
- 管理员登录（JWT + HttpOnly Cookie，PBKDF2 密码哈希）
- 概览：书签 / 分类 / 点击 / 今日访问、7 天趋势图、分类分布、热门书签、最近添加
- 分类管理：增删改查、父级分类、Font Awesome 图标选择、权重、私密
- 链接管理：搜索筛选、分页、批量删除 / 移动 / 私密 / 置顶、URL 智能识别标题描述图标（多尺寸高清图标 + 有效性校验，支持 AI 推断站点名与精简过长标题）
- 用户管理：新增、编辑、禁用、重置密码、角色；保护最后一个管理员
- 导入导出：Chrome / Edge 书签 HTML、iNav JSON、**OneNav JSON / HTML 迁移**；自动去重
- 快速添加：生成浏览器 Bookmarklet，任意网页一键收藏到默认分类，自动抓取图标并精简过长标题，配置 AI 后自动归类
- AI 智能归类（可选）：接入 OpenAI 兼容模型，为书签批量推荐分类，确认后才写入；识别链接时可用 AI 推断站点名、精简过长或带分隔符的标题
- 站点设置：站点信息、搜索引擎、主题色、头部风格、天气坐标、统计开关
- 概览支持「清空统计」，重置访问 / 点击日志与点击量
- 个人中心：资料修改、修改密码

### 工程
- 配置驱动数据库：`config.yaml` 切换 `sqlite` / `mysql`
- 环境变量覆盖（Docker / systemd 部署友好）
- 首次启动自动建表、创建管理员、导入演示数据
- FastAPI 自动 API 文档：`/docs`
- 前端构建产物由 FastAPI 直接托管，单端口部署
- 响应式管理表格：按视口自动收起次要列，手机端保留核心信息与行内操作
- 站点主题色会同步应用在前台、登录页与后台控件
- 附带 47 项端到端 API 冒烟测试

---

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.10+、FastAPI、SQLAlchemy 2、Uvicorn、PyJWT、PyMySQL |
| 前端 | Vue 3、Vite、Vue Router、Pinia、Element Plus、ECharts、Font Awesome 6 |
| 数据库 | SQLite 3（默认）/ MySQL 8.0 |
| 部署 | 单进程 Uvicorn，前端静态文件由后端托管 |

---

## 快速开始

### 1. 安装后端依赖

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

也可以使用 [uv](https://docs.astral.sh/uv/) 在 `backend` 目录创建虚拟环境（`start-backend.bat` 默认使用该环境）：

```bash
cd backend
uv venv
uv pip install -r ..\requirements.txt
cd ..
```

> 如果 PowerShell 禁止执行激活脚本，可先执行
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`，或直接使用 `.venv\Scripts\python.exe`。

### 2. 准备配置文件

仓库不会提交真实配置（`config.yaml` 已加入 `.gitignore`）。首次部署时复制示例配置，并按需修改管理员密码、JWT 密钥和数据库连接：

```bash
# Windows PowerShell
Copy-Item config.yaml.example config.yaml

# macOS / Linux
cp config.yaml.example config.yaml
```

> `config.yaml.example` 中的管理员密码是示例值，首次启动前请修改。

### 3. 构建前端

```bash
cd frontend
npm install          # 或 pnpm install
npm run build
cd ..
```

构建产物输出到 `frontend/dist`，FastAPI 会自动托管。

### 4. 启动

```bash
python run.py
```

打开 <http://127.0.0.1:8000>，后台地址 <http://127.0.0.1:8000/admin/login>。

> Windows 下可直接双击 `start-backend.bat`（使用 `backend\.venv`，需先按上面的 uv 步骤建好环境）和 `start-frontend.bat` 启动。

**默认管理员**

| 用户名 | 密码 |
| --- | --- |
| `admin` | `iNav20261202@sz` |

> 首次登录后请立即在「个人中心 → 修改密码」中更换默认密码，并修改
> `config.yaml` 中的 `security.secret_key`。

### 5. 开发模式（前后端分离）

```bash
# 终端 1：后端（8000）
uvicorn backend.app.main:app --reload --port 8000

# 终端 2：前端（5173，已配置 /api 与 /quick-add 代理到 8000）
cd frontend
npm run dev
```

前端开发地址：<http://127.0.0.1:5173>。

---

## 配置说明（config.yaml）

```yaml
app:
  name: iNav
  host: 0.0.0.0          # 监听地址
  port: 8000             # 监听端口
  debug: false           # true 时开启 SQL 日志与热重载
  cors_origins:          # 仅开发时前端跨域需要
    - http://localhost:5173

database:
  type: sqlite           # sqlite | mysql
  sqlite:
    path: data/inav.db
  mysql:
    host: 127.0.0.1
    port: 3306
    user: inav
    password: "change-me"
    database: inav
    charset: utf8mb4
    pool_size: 10
    max_overflow: 20

security:
  secret_key: "inav-please-change-this-secret-key-2026"
  access_token_expire_minutes: 720

admin:
  username: admin
  password: "iNav20261202@sz"
  nickname: 管理员
  email: ""

seed_demo: true          # 数据库为空时导入 data/seed/demo_data.json

# 可选：AI 自动归类（默认关闭，详见下方「AI 智能归类」）
ai:
  enabled: false
  base_url: "https://api.deepseek.com/v1"
  api_key: ""
  model: "deepseek-chat"
  timeout: 60            # 单次请求超时（秒）
  batch_size: 15         # 每次打包多少条书签
  send_private_links: false
  shorten_titles: true   # 识别时对过长或带分隔符的标题用 AI 精简
```

- 表结构在启动时由 SQLAlchemy 自动创建（`create_all`），无需手动执行 SQL。
- 管理员只在**数据库中不存在同名账号**时创建；修改配置不会覆盖已有密码。
- 想从空白站点开始：在首次启动前把 `seed_demo` 设为 `false`，并删除已有数据库文件。

### 环境变量覆盖

适合 Docker / systemd / CI，不需要改配置文件：

| 环境变量 | 作用 |
| --- | --- |
| `INAV_CONFIG` | 指定配置文件路径 |
| `INAV_DB_TYPE` | `sqlite` / `mysql` |
| `INAV_DB_HOST` / `INAV_DB_PORT` / `INAV_DB_USER` / `INAV_DB_PASSWORD` / `INAV_DB_NAME` / `INAV_DB_CHARSET` | MySQL 连接信息 |
| `INAV_SECRET_KEY` | JWT 密钥 |
| `INAV_ADMIN_USERNAME` / `INAV_ADMIN_PASSWORD` / `INAV_ADMIN_NICKNAME` | 首次建库时的管理员账号 |
| `INAV_AI_ENABLED` / `INAV_AI_BASE_URL` / `INAV_AI_API_KEY` / `INAV_AI_MODEL` | AI 归类配置（适合容器部署，避免 Key 落盘） |

---

## 切换到 MySQL 8.0

1. 安装依赖（已包含在 `requirements.txt`）：

   ```bash
   pip install pymysql
   ```

2. 创建账号（可选；iNav 会在启动时尝试自动创建数据库）：

   ```sql
   CREATE DATABASE IF NOT EXISTS inav
     DEFAULT CHARACTER SET utf8mb4
     COLLATE utf8mb4_unicode_ci;
   CREATE USER 'inav'@'%' IDENTIFIED BY '你的强密码';
   GRANT ALL PRIVILEGES ON inav.* TO 'inav'@'%';
   FLUSH PRIVILEGES;
   ```

3. 修改 `config.yaml`：

   ```yaml
   database:
     type: mysql
     mysql:
       host: 127.0.0.1
       port: 3306
       user: inav
       password: "你的强密码"
       database: inav
       charset: utf8mb4
   ```

4. 重启服务：

   ```bash
   python run.py
   ```

首次连接 MySQL 会自动建表；若数据库为空且 `seed_demo: true`，会写入演示分类与书签。已有 SQLite 数据不会自动迁移，请先在后台「导入与导出」导出 JSON，再切库后导入。

> **注意**：自动创建数据库需要账号具备 `CREATE` 权限。如果使用云数据库或权限受限，请先手动建库，再把 `database` 指向它。
>
> MySQL 8 默认使用 `caching_sha2_password`，PyMySQL 1.1+ 已支持；若使用极老的客户端库请升级。

---

## 数据备份与迁移

后台「导入与导出」：

- **导出 JSON**：iNav 完整数据（分类、链接、权重、隐私设置、点击量），适合备份与换库。
- **导出 HTML**：标准 Netscape Bookmark 格式，可直接导入 Chrome / Edge / Firefox。
- **导入 HTML**：浏览器书签管理器 → 导出书签 → 上传；文件夹会转成分类。
- **导入 JSON**：支持 iNav 导出格式以及 OneNav 的 `categories` / `links` 结构。
- **去重规则**：按 URL 忽略末尾斜杠比较；已存在的链接跳过，不覆盖现有数据。

OneNav 迁移建议：OneNav 后台「数据备份」导出 JSON → 在 iNav「导入与导出」上传即可（会保留分类、私密属性与点击量）。

---

## 统计口径

- **今日访问**：前台首页每加载一次 +1；后台概览操作不计入访问。为保证数据真实，已取消按 IP 的 30 分钟去重，刷新首页就会增长。
- **今日点击**：书签卡片被点击一次 +1，访问日志保留 IP / User-Agent 便于排查；点击后侧边栏总点击立即 +1，切回页面时自动拉取最新统计，无需手动刷新。
- **演示数据**：`data/seed/demo_data.json` 只生成分类与书签，不再写入伪造的访问、点击数据。
- **清空统计**：概览底部提供「清空统计」，会删除访问 / 点击日志并将所有书签点击量归零，不影响书签、分类和用户。

---

## 浏览器快速添加（Bookmarklet）

登录后台 →「内容管理 → 快速添加」，把页面上的 **添加到 iNav** 按钮拖到浏览器书签栏即可。以后打开任意网页，点一下书签栏按钮，就会把当前网页的标题和地址保存进 iNav。

![快速添加](docs/screenshots/quick-add.png)

实现原理：

1. 后台为管理员生成独立 token；
2. Bookmarklet 打开 `/quick-add#token=...&url=...&title=...`，token 放在 URL hash 中，不进入服务端访问日志；
3. 弹窗页面把 token、URL、标题以 JSON POST 到 `/api/quick-add`；
4. 后端校验 token、URL 去重，按「快速添加」页设置的默认分类写入书签；标题过长或含分隔符时会复用同一 AI 精简逻辑，并尝试抓取站点图标。

等价 JavaScript 代码（后台页面会自动生成并填入真实 token）：

```js
javascript:(function () {
  var u = encodeURIComponent(location.href);
  var t = encodeURIComponent(document.title);
  var base = 'http://your-host:8000/quick-add#token=YOUR_TOKEN&url=';
  var w = window.open(base + u + '&title=' + t, 'inav_quick_add', 'width=460,height=440');
  if (!w) location.href = base + u + '&title=' + t;
})()
```

> 如果 iNav 使用 HTTPS，请把代码中的 `http://` 改为 `https://`。Token 等同于「添加书签」权限，请勿公开分享；在「快速添加」页可随时重新生成，旧工具会立即失效。

---

## 天气位置

后台「站点设置 → 天气组件」提供两种方式，不需要再手动查经纬度：

- **城市搜索**：输入城市名（中英文均可），从结果中选择即可自动填入城市、纬度、经度；
- **自动定位**：点击按钮并允许浏览器获取位置，自动填入当前位置和坐标。

![天气位置选择](docs/screenshots/weather-location.png)

定位依赖浏览器的安全上下文，`localhost` / `127.0.0.1` 或 HTTPS 域名可用；通过内网 HTTP 地址访问时浏览器会禁用定位，此时直接使用城市搜索即可。保存后天气为站点级配置，所有访客看到同一个城市。

---

## AI 智能归类（可选）

书签多了之后，最累的是**整理**。这个功能让模型根据标题、网址和描述推荐分类，你确认后才会真正移动。

**默认关闭**，不配置时后台不会出现可用入口，也不会有任何 AI 请求。

### 启用方式

在 `config.yaml` 中配置 `ai` 段后重启服务：

```yaml
ai:
  enabled: true
  base_url: "https://api.deepseek.com/v1"
  api_key: "你的 API Key"
  model: "deepseek-chat"
  timeout: 60
  batch_size: 15
  send_private_links: false
  shorten_titles: true     # 识别链接时用 AI 精简过长或带分隔符的标题
```

兼容 **OpenAI Chat Completions 协议**，所以可以接：

| 服务 | base_url | model 示例 |
| --- | --- | --- |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 阿里通义 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 月之暗面 | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| 火山方舟 | 以控制台给出的接入地址为准（常见为 `https://ark.cn-beijing.volces.com/api/v3`） | 控制台里的模型名 / 推理接入点 |
| 本地 Ollama | `http://127.0.0.1:11434/v1` | `qwen2.5:7b`（api_key 随便填） |

> `base_url` 会拼上 `/chat/completions` 作为请求地址；如果你的平台地址本身不以 `/v1` 结尾，直接照控制台给的填即可。

容器部署可用环境变量代替配置文件：`INAV_AI_ENABLED`、`INAV_AI_BASE_URL`、`INAV_AI_API_KEY`、`INAV_AI_MODEL`。

### 使用方式

1. 「链接管理」工具栏点击 **AI 智能归类**；
2. 选择范围：**选中的 N 条** 或 **当前筛选的全部书签**；
3. 点击「开始分析」，分批请求模型并显示进度；
4. 在结果表格中核对「当前分类 → 建议分类 + 置信度 + 理由」，可只看需要调整的、只保留高置信度；
5. 点击「应用 N 条建议」才会写入数据库。

编辑单个链接时，「所属分类」右侧的 ✨ 按钮也可以直接让 AI 推荐一个分类。

### 识别链接时的 AI 辅助

点击「识别」抓取网页信息时，AI 还会做两件事：

- **推断站点名**：页面拿不到标题（如站点 302 跳转到 JS 登录中转页、纯前端渲染）时，让模型根据网址给出常用站点名称与简短描述；
- **精简标题**：页面标题超过 20 个字符，或包含 `|`、`-`、`:`、`»` 等分隔符时，让模型生成适合书签卡片显示的短标题；其余标题保持原样。

AI 未配置、超时（标题精简 12 秒）或返回异常时会自动回落到原标题，不阻塞识别；结果只是预填，在保存前仍可手动修改。不需要标题精简时，把 `ai.shorten_titles` 设为 `false` 即可关闭（站点名推断不受影响）。

### 快速添加也会自动归类

配置好 AI 后，浏览器书签工具同样会走一次分类推荐：

- 添加成功时弹窗会显示 `✦ AI 自动归类 · 置信度 xx%`；
- 同时复用识别逻辑：标题过长或带分隔符时调用 AI 精简（受 `ai.shorten_titles` 控制），并尝试抓取站点图标保存；
- 预测失败、超时（默认 8 秒）或未配置 AI 时，自动回落到「快速添加」页设置的默认分类，不会阻塞收藏；
- 在「快速添加」页可以用 **使用 AI 自动归类** 开关关闭该行为；
- 如果默认分类是私密分类且未开启 `ai.send_private_links`，则跳过 AI，避免把内网地址发出去。

### 隐私与成本

- 只发送**标题、网址、描述**，不发送账号数据；
- 私密书签**默认跳过**（URL 里常含内网地址或 token），确实需要时再设置 `ai.send_private_links: true`；
- 结果只是建议，不会自动改数据，可随时关闭功能；
- 成本按 token 计：数百条书签约几次请求，一般不到几分钱；
- 想完全不出内网，就用 Ollama 指向本地模型。

---

## API

- Swagger UI：<http://127.0.0.1:8000/docs>
- OpenAPI JSON：<http://127.0.0.1:8000/openapi.json>
- 健康检查：`GET /api/health`

主要路由前缀：

| 前缀 | 说明 |
| --- | --- |
| `/api/auth` | 登录、当前用户、改密、资料 |
| `/api/public` | 前台数据、访问记录、点击统计 |
| `/api/admin/categories` | 分类管理 |
| `/api/admin/links` | 链接管理与元数据识别（`/fetch-meta`、`/reorder`） |
| `/api/admin/users` | 用户管理 |
| `/api/admin/settings` | 站点设置 |
| `/api/admin/stats` | 概览统计 |
| `/api/admin/stats/reset` | 清空访问 / 点击统计 |
| `/api/admin/export` / `/api/admin/import` | 导入导出 |
| `/api/quick-add` | 浏览器书签工具免登录添加（token 校验） |
| `/api/admin/quick-add/token` | 生成 / 查看快速添加 token |
| `/api/admin/ai/status` | AI 配置状态 |
| `/api/admin/ai/suggest` | 批量分类建议（按 id 或筛选条件） |
| `/api/admin/ai/suggest-for-link` | 单条书签分类建议 |

---

## 目录结构

```text
iNav/
├── config.yaml               # 全部运行配置
├── requirements.txt
├── run.py                    # 生产启动入口
├── backend/
│   └── app/
│       ├── main.py           # FastAPI 应用与 SPA 托管
│       ├── config.py         # YAML + 环境变量配置
│       ├── database.py       # 引擎、会话、SQLite/MySQL 适配
│       ├── models.py         # User / Category / Link / Setting / 日志
│       ├── schemas.py        # Pydantic 校验模型
│       ├── security.py       # PBKDF2 密码哈希 + JWT
│       ├── deps.py           # 登录 / 管理员依赖
│       ├── seed.py           # 初始化管理员、设置与演示数据
│       └── routers/          # auth / public / quick_add / ai / 各管理路由
├── data/
│   ├── seed/demo_data.json   # 演示书签
│   └── inav.db               # SQLite 数据库（运行时生成）
├── frontend/
│   ├── public/               # favicon.ico / apple-touch-icon 等
│   ├── src/
│   │   ├── views/            # 首页、登录、后台页面
│   │   ├── components/       # 搜索、时钟、天气、卡片、侧边栏、链接编辑抽屉、AI 归类弹窗
│   │   ├── composables/      # 视口宽度等复用逻辑
│   │   ├── api/              # axios 封装
│   │   ├── stores/           # Pinia 登录状态
│   │   └── styles/           # 设计变量、全局样式、前台深色主题
│   └── dist/                 # 构建产物（由后端托管）
├── scripts/
│   └── smoke_test.py         # 端到端 API 冒烟测试
└── docs/screenshots/
```

---

## 测试

服务启动后执行：

```bash
python scripts/smoke_test.py
```

如果管理员密码与默认示例不同，可用环境变量覆盖：

```bash
INAV_SMOKE_PASSWORD="你的管理员密码" python scripts/smoke_test.py
```

覆盖登录、权限、私密可见性、分类/链接/用户 CRUD、批量操作、点击统计、JSON/HTML 导出、浏览器书签导入、OneNav JSON 迁移、快速添加、AI 归类入口、去重、设置生效等 47 项检查。测试会自动清理自己创建的测试数据。

前端页面已经过高分屏与移动端（390px）实际浏览器验证，截图见 `docs/screenshots/`。

---

## 安全建议

1. **修改默认密码**：`admin / iNav20261202@sz` 仅用于首次登录。
2. **修改 JWT 密钥**：`security.secret_key` 不要使用示例值。
3. **启用 HTTPS**：建议使用 Caddy / Nginx 反向代理并配置证书。
4. **限制后台暴露**：如无公网需求，仅监听内网或通过 VPN 访问 `/admin`。
5. **定期备份**：后台导出 JSON；SQLite 可直接备份 `data/inav.db`。
6. 导入的书签 HTML / JSON 可能包含私密链接，请妥善保管导出文件。
7. **AI Key 只放在配置文件或环境变量里**，不要提交到仓库；启用 AI 时注意书签 URL 可能含内网地址，必要时改用本地 Ollama 或保持 `send_private_links: false`。

Nginx 反向代理示例：

```nginx
server {
    listen 80;
    server_name nav.example.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 常见问题

**Q：天气不显示？**

天气来自 `api.open-meteo.com`，需要浏览器能访问外网；失败时卡片会显示书签概览数据。可在「站点设置 → 天气组件」关闭或修改城市经纬度。

**Q：部分网站图标不显示？**

图标优先使用链接保存的 `icon`：可在链接编辑里手动填写，或由「识别」从页面 `<link rel="icon">`、Web App Manifest、`/apple-touch-icon.png` 等按尺寸挑选并校验有效性；没有可用图标时再尝试站点根目录 `/favicon.ico`。都失败或站点本身没有有效图标时，显示首字母渐变图标。

**Q：切换 MySQL 后没有数据？**

建表会执行，但数据库是新的。请先在原 SQLite 后台导出 JSON，切换后在新的后台导入。

**Q：忘记管理员密码？**

如果还有其他管理员，直接用它重置；否则可临时用 SQLite 工具清空 `users` 表中的管理员记录，重启后会按 `config.yaml` 的 `admin` 配置重新创建。生产环境请先备份数据库。

**Q：可以关闭演示数据吗？**

可以。把 `seed_demo` 改为 `false`，删除数据库后重启即可得到空白站点。

**Q：AI 归类报错或很慢？**

先看 `GET /api/admin/ai/status` 返回的 `message`：

- `AI 功能未启用` / `缺少 AI API Key`：检查 `config.yaml` 的 `ai` 段并重启；
- `AI 服务鉴权失败`：`api_key` 不正确或已过期；
- `AI 服务返回 4xx`：检查 `base_url` 与 `model` 是否匹配该平台（多数平台用 `/v1` 结尾，火山方舟等以自己的控制台地址为准）；
- 超时：把 `ai.timeout` 调大，或减少 `ai.batch_size`。

快速添加的分类推荐与标题精简都有 8 秒硬超时，识别链接时的标题精简为 12 秒；超时会自动回落（默认分类 / 原标题），不影响收藏。

---

## License

MIT。可自由用于个人或商业自托管场景。
