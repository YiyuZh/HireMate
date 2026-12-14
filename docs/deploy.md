# HireMate v2 部署与运维说明

## 拓扑说明

- `hiremate-api`：FastAPI + SQLite（数据卷 `hiremate_data -> /app/data/hiremate_v2.db`），内部监听 `8000`，内置 Tesseract (`chi_sim+eng`) 与 Poppler。
- `hiremate-web`：Nginx 静态托管 React 构建产物，内部监听 `80`。
- `hiremate-caddy`：全站共享反向代理网关（`Caddyfile` 路由 `/api/* -> hiremate-api:8000`，其余请求 -> `hiremate-web:80`）。

> **重要**：`hiremate-caddy` 承载全站多个域名（包含主站与智面）。日常发布 HireMate 时**严禁**执行 `docker compose down` 或重启 `caddy` 服务，必须只重建并启动应用容器。

## 安全发布步骤（仅更新 HireMate 应用）

```bash
cd /opt/apps/hiremate

# 1. 确认 .env 包含 HIREMATE_JWT_SECRET（至少 16 位随机字符串）
#    以及原有 hiremate-caddy 所需的域名与 PORTAL_GATEWAY_TOKEN。

# 2. 仅构建并重启 hiremate-api 与 hiremate-web（--no-deps 不触碰 hiremate-caddy）
docker compose up -d --build --no-deps hiremate-api hiremate-web

# 3. 检查容器状态与健康检查
docker compose ps hiremate-api hiremate-web
docker exec hiremate-api python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).read().decode())"
```

## 旧数据与回滚说明

- HireMate v2 使用独立 SQLite 文件 `/app/data/hiremate_v2.db`，不会改动或删除服务器原有 MySQL 数据卷 `hiremate_hiremate_mysql_data`。
- 重构前的旧版代码已打本地 tag `legacy-final` 留底。
- 如需校验静态资源链，可运行：
  `python scripts/check_hiremate_static_chain.py --url https://hiremate.zenithy.art`
