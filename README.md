
# lucy1.0.env
*.db
__pycache__/
.venv/
.idea/
.DS_Store

# lucyniubi1.0 V1.1 — 电脑端管理后台增强版

本项目提供：
- FastAPI 后端、SQLite 开发数据库（可切换 PostgreSQL）
- 管理员登录、一次性设备绑定码、设备心跳和设备列表
- 电脑端总览统计、设备搜索筛选、设备资料编辑、批量分组
- 操作审计记录（绑定码创建、设备绑定、资料编辑、批量分组）
- 中文网页管理后台
- Android Kotlin Agent 源码：手动输入绑定码、注册、周期性上报基础设备状态

**当前边界：** 当前是设备登记与状态管理版本，不包含屏幕采集、远程点击、隐蔽控制、应用静默安装或绕过 Android 权限。未提供已签名 APK；请用 Android Studio 编译。设备绑定需要员工知情同意。后台操作记录保存在本地数据库。

## 快速启动（本地电脑）
需要 Python 3.11+。
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
打开 http://127.0.0.1:8000 。首次启动会按 `.env` 创建管理员。请立即修改默认密码和 SECRET_KEY。

## 云服务器部署
1. 准备 Ubuntu 24.04 云服务器和域名。
2. 将本目录上传服务器。
3. 修改 `deploy/.env` 中的 `ADMIN_PASSWORD`、`SECRET_KEY`，并配置 `BASE_URL`。
4. 在项目根目录执行：
```bash
docker compose --env-file deploy/.env -f deploy/docker-compose.yml up -d --build
```
5. 正式公网使用前必须配置 HTTPS 反向代理和防火墙；不要在公网直接暴露未加 TLS 的登录或设备接口。当前 compose 默认仅绑定 127.0.0.1:8000，需由 Nginx/Caddy 终止 TLS。

## Android Agent
使用 Android Studio 打开 `android-agent/`，等待 Gradle 同步，设置服务器 HTTPS 地址，运行到测试手机。
- 先在网页后台创建一次性绑定码。
- 在手机 Agent 输入服务器地址与绑定码。
- 用户确认后注册；Agent 通过 WorkManager 周期性上报电量、型号、Android 版本和网络类型。
- Android 版本、厂商后台限制可能影响后台任务频率；心跳不是实时定位或实时控制。

## 默认演示管理员
本地 `.env.example` 的账号密码仅供首次本地测试。正式部署必须更换。

## Render 临时测试部署

请参阅同目录的 `RENDER_DEPLOY_GUIDE.md`。根目录 `render.yaml` 可通过 Render Blueprint 创建临时免费 Web Service，使用临时 SQLite 数据库。免费服务文件系统不持久，休眠、重启或重新部署可能丢失数据，不可用于生产数据。

services:
  - type: web
    name: lucyniubi1-control
    runtime: python
    plan: free
    region: singapore
    rootDir: backend
    buildCommand: pip install -r requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /health
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.8
      - key: SECRET_KEY
        generateValue: true
      - key: ADMIN_USERNAME
        value: admin
      - key: ADMIN_PASSWORD
        sync: false
      - key: PAIRING_CODE_TTL_MINUTES
        value: "15"

# lucyniubi1.0 V1.1 — Render 免费临时测试部署（SQLite）

本包用于演示和接口联调。只支持员工知情授权下的设备登记、基础状态心跳、分组和审计。

## 部署前准备

1. 将整个 `lucyniubi1.0_source` 文件夹上传到一个 GitHub **Private** 仓库。
2. 不要提交 `.env`、密码、设备令牌或真实员工资料。
3. 由家长/监护人或负责云账户的成年人协助注册、检查平台条款和任何潜在费用。

## Render 部署

1. 登录 Render Dashboard。
2. 选择 **New → Blueprint**，连接刚才的私有 GitHub 仓库。
3. 选择仓库根目录中的 `render.yaml`。
4. Render 提示输入 `ADMIN_PASSWORD` 时，设置一个只用于本次测试的强密码，不要复用其他网站密码。
5. 检查服务计划为 **Free**、区域为 **Singapore**，然后创建/部署。
6. 等待部署状态变为 Live，从 Render 服务页面打开自动分配的 `https://<服务名>.onrender.com` 地址。
7. 管理员用户名为 `admin`，密码为部署时输入的 `ADMIN_PASSWORD`。
8. 在网址后打开 `/health`，正常时应返回 `status` 为 `ok` 的 JSON。

## 本测试版数据库与免费版限制

- 本配置不创建 PostgreSQL，也不创建持久磁盘；应用使用默认 SQLite 文件 `./lucyniubi.db`。
- Render 免费 Web Service 的文件系统是临时的。服务休眠、重启、重新部署时，SQLite 数据可能丢失。请把设备列表、绑定记录和审计记录都视为可随时清空的演示数据。
- 免费 Web Service 连续 15 分钟没有入站流量后会休眠；下次访问通常约一分钟唤醒。
- 免费服务不适合生产环境。不要存放真实个人资料、真实员工信息或敏感凭证。

## 故障排查

- 部署失败：打开 Render 服务的 **Logs**，查看依赖安装和启动日志。
- 启动失败：确认 `ADMIN_PASSWORD` 已填写，`SECRET_KEY` 已自动生成。
- 健康检查：访问 `/health`。
- 页面首次打开较慢：免费服务可能正在从休眠状态唤醒。

## 安全边界

仅将经明确授权、使用者知情的测试设备登记到后台。当前版本是设备登记与基础状态管理测试，不是完整远程控制系统。不要尝试绕过 Android 权限或进行隐蔽采集。
