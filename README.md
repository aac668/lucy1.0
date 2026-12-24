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
