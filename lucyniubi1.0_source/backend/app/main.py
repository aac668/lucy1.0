import os, secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from dotenv import load_dotenv
load_dotenv()
from .db import Base, engine, get_db, SessionLocal
from .models import Admin, PairingCode, Device, AuditEvent
from .security import pwd, make_admin_token, verify_admin_token, hash_secret

Base.metadata.create_all(bind=engine)
app = FastAPI(title="lucyniubi1.0 API", version="1.0.1")

def seed_admin():
    with SessionLocal() as db:
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "ChangeThisNow_123!")
        if not db.scalar(select(Admin).where(Admin.username == username)):
            db.add(Admin(username=username, password_hash=pwd.hash(password)))
            db.commit()
seed_admin()

class LoginIn(BaseModel):
    username: str
    password: str

class PairIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)

class RegisterIn(BaseModel):
    code: str
    name: str
    model: str = "Unknown"
    android_version: str = "Unknown"

class DeviceUpdateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    group_name: str = Field(default="未分组", min_length=1, max_length=80)

class BulkGroupIn(BaseModel):
    device_ids: list[int] = Field(min_length=1, max_length=100)
    group_name: str = Field(min_length=1, max_length=80)

class HeartbeatIn(BaseModel):
    battery: int = Field(ge=-1, le=100)
    network: str = Field(default="Unknown", max_length=40)
    model: str = Field(default="Unknown", max_length=120)
    android_version: str = Field(default="Unknown", max_length=40)

def admin_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "需要管理员登录")
    try:
        return verify_admin_token(authorization[7:])
    except Exception:
        raise HTTPException(401, "登录已过期")

def audit(db: Session, actor: str, action: str, detail: str):
    db.add(AuditEvent(actor=actor, action=action, detail=detail[:500]))
    db.commit()

@app.get("/", response_class=HTMLResponse)
def index():
    return (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")

@app.post("/api/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    admin = db.scalar(select(Admin).where(Admin.username == data.username))
    if not admin or not pwd.verify(data.password, admin.password_hash):
        raise HTTPException(401, "账号或密码错误")
    return {"access_token": make_admin_token(admin.username), "token_type": "bearer"}

@app.post("/api/pairing-codes")
def create_pairing(data: PairIn, _: str = Depends(admin_user), db: Session = Depends(get_db)):
    code = secrets.token_urlsafe(9)
    ttl = int(os.getenv("PAIRING_CODE_TTL_MINUTES", "15"))
    row = PairingCode(code=code, expires_at=datetime.now(timezone.utc)+timedelta(minutes=ttl), used=False)
    db.add(row); db.commit()
    audit(db, "admin", "创建绑定码", f"设备名称：{data.name}")
    return {"code": code, "expires_in_minutes": ttl, "device_name": data.name}

@app.post("/api/devices/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    row = db.scalar(select(PairingCode).where(PairingCode.code == data.code, PairingCode.used == False))
    now = datetime.now(timezone.utc)
    if not row or row.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(400, "绑定码无效、已使用或已过期")
    token = secrets.token_urlsafe(32)
    device = Device(name=data.name, model=data.model, android_version=data.android_version,
                    token_hash=hash_secret(token), last_seen=now)
    row.used = True
    db.add(device); db.commit(); db.refresh(device)
    audit(db, "device", "设备绑定", f"设备：{device.name}（ID {device.id}）")
    return {"device_id": device.id, "device_token": token}

def device_auth(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "设备未认证")
    token_hash = hash_secret(authorization[7:])
    device = db.scalar(select(Device).where(Device.token_hash == token_hash))
    if not device: raise HTTPException(401, "设备凭证无效")
    return device

@app.post("/api/devices/heartbeat")
def heartbeat(data: HeartbeatIn, device: Device = Depends(device_auth), db: Session = Depends(get_db)):
    device.battery = data.battery
    device.network = data.network
    device.model = data.model
    device.android_version = data.android_version
    device.last_seen = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True}

@app.get("/api/devices")
def devices(_: str = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Device).order_by(Device.id.desc())).all()
    now = datetime.now(timezone.utc)
    result = []
    for d in rows:
        seen = d.last_seen
        if seen.tzinfo is None: seen = seen.replace(tzinfo=timezone.utc)
        result.append({"id": d.id, "name": d.name, "model": d.model,
          "android_version": d.android_version, "battery": d.battery,
          "network": d.network, "group_name": d.group_name,
          "online": (now-seen).total_seconds() < 180,
          "last_seen": seen.isoformat()})
    return result

@app.get("/health")
def health():
    return {"status": "ok", "service": "lucyniubi1.0"}


@app.get("/api/dashboard")
def dashboard(_: str = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Device)).all()
    now = datetime.now(timezone.utc)
    online = 0
    for d in rows:
        seen = d.last_seen
        if seen and seen.tzinfo is None: seen = seen.replace(tzinfo=timezone.utc)
        if seen and (now-seen).total_seconds() < 180: online += 1
    return {"total": len(rows), "online": online, "offline": len(rows)-online,
            "groups": len({(d.group_name or "未分组") for d in rows}),
            "low_battery": sum(1 for d in rows if d.battery >= 0 and d.battery <= 20)}

@app.patch("/api/devices/{device_id}")
def update_device(device_id: int, data: DeviceUpdateIn, actor: str = Depends(admin_user), db: Session = Depends(get_db)):
    device = db.get(Device, device_id)
    if not device: raise HTTPException(404, "设备不存在")
    old = f"{device.name}/{device.group_name}"
    device.name = data.name.strip()
    device.group_name = data.group_name.strip() or "未分组"
    db.commit()
    audit(db, actor, "编辑设备资料", f"设备 ID {device_id}：{old} → {device.name}/{device.group_name}")
    return {"ok": True}

@app.post("/api/devices/bulk-group")
def bulk_group(data: BulkGroupIn, actor: str = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Device).where(Device.id.in_(data.device_ids))).all()
    for device in rows: device.group_name = data.group_name.strip()
    db.commit()
    audit(db, actor, "批量分组", f"{len(rows)} 台设备 → {data.group_name}")
    return {"updated": len(rows)}

@app.get("/api/groups")
def groups(_: str = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Device.group_name)).all()
    return sorted({x or "未分组" for x in rows})

@app.get("/api/audit")
def audit_events(_: str = Depends(admin_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(200)).all()
    return [{"id": x.id, "actor": x.actor, "action": x.action, "detail": x.detail,
             "created_at": x.created_at.isoformat() if x.created_at else ""} for x in rows]
