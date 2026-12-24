import os, hashlib
from datetime import datetime, timedelta, timezone
from jose import jwt
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", "INSECURE_DEV_ONLY_CHANGE_ME")
ALGORITHM = "HS256"

def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def make_admin_token(username: str) -> str:
    return jwt.encode({"sub": username, "exp": datetime.now(timezone.utc)+timedelta(hours=8)}, SECRET_KEY, algorithm=ALGORITHM)

def verify_admin_token(token: str) -> str:
    data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return data["sub"]
