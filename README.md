# 数据分析系统

前后端分离的开发起点。首页展示 FastAPI 和 PostgreSQL 的实时连接结果，健康检查只执行 `SELECT 1`，无需建表或登录。

## 准备环境

- Python 3.11 及以上版本，安装 PostgreSQL 客户端库 libpq。Debian / Ubuntu 可安装 `libpq5`，macOS 可通过 Homebrew 安装 `libpq`。
- 可访问的 PostgreSQL 数据库和允许连接的账号。
- Node.js 22.12 及以上版本和 npm。前端使用 Vite、Vue 3 和 Element Plus。

以下命令从项目根目录开始，在两个终端分别执行。

## 启动后端

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

按实际连接信息编辑 `backend/.env`。已有同名进程环境变量优先。请勿提交密码或本地配置文件。

| 必填变量 | 含义 | 示例 |
| --- | --- | --- |
| DB_HOST | PostgreSQL 主机 | 127.0.0.1 |
| DB_PORT | 端口，范围 1 至 65535 | 5432 |
| DB_NAME | 已有数据库名 | postgres |
| DB_USER | 连接账号 | postgres |
| DB_PASSWORD | 连接密码 | 填写实际密码 |

```sh
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

启动时校验配置并连接数据库。缺少配置会列出变量名，端口无效或连接失败会输出原因并退出。启动成功后可访问 [健康检查](http://127.0.0.1:8000/api/health)。

## 启动前端

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

打开 [首页](http://127.0.0.1:5173/)。页面通过同源路径 `/api/health` 请求后端，Vite 开发和预览服务默认代理到 `http://127.0.0.1:8000`。若后端地址不同，将 `frontend/.env.example` 复制为 `frontend/.env` 并修改 `API_PROXY_TARGET`，然后重启前端。分容器运行时，请使用前端容器能访问的后端地址，例如 `http://python:8000`。

## 接口与验证

每次 `GET /api/health` 都重新检查数据库。正常返回 HTTP 200。

```json
{"status":"ok","database":"connected"}
```

服务运行期间数据库不可达时返回 HTTP 503。恢复连接后可直接重试。

```json
{"status":"error","database":"disconnected","reason":"数据库连接失败或查询超时"}
```

首页自动发起检查。请求失败或超过 10 秒时显示提示，点击「重新检查」即可重试。

- 后端在已激活虚拟环境的 `backend` 目录执行 `python -m unittest -v test_health`。测试模拟数据库，不修改真实数据。
- 前端在 `frontend` 目录执行 `npm run build` 构建，执行 `npm run preview` 本地预览产物。
