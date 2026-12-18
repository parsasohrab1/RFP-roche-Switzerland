"""Authentication, authorization and audit primitives for OphthaBridge.

Production deployments must provide a strong JWT_SECRET. Local development may
use an ephemeral secret, which intentionally invalidates tokens on restart.
"""
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import DateTime, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
SECRET = os.getenv("JWT_SECRET")
if SECRET is not None and len(SECRET.encode("utf-8")) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 bytes")
if not SECRET:
    if APP_ENV in {"production", "prod"}:
        raise RuntimeError("JWT_SECRET is required in production")
    SECRET = secrets.token_urlsafe(48)

ALGORITHM = "HS256"
TOKEN_TTL_SECONDS = 3600
password_hash = PasswordHash.recommended()
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(30), default="viewer")
    active: Mapped[bool] = mapped_column(default=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_email: Mapped[str] = mapped_column(String(255), default="anonymous")
    action: Mapped[str] = mapped_column(String(100))
    resource: Mapped[str] = mapped_column(String(255), default="")
    ip_address: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(bind=engine)
router = APIRouter(prefix="/api/auth", tags=["authentication"])


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: str = "viewer"

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not 12 <= len(value) <= 128:
            raise ValueError("Password must contain 12 to 128 characters")
        return value


def audit(db: Session, actor: str, action: str, resource: str = "", ip: str = ""):
    db.add(AuditEvent(actor_email=actor, action=action, resource=resource, ip_address=ip))
    db.commit()


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email or not payload.get("exp"):
            raise JWTError("Required claims missing")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.active:
        raise HTTPException(status_code=401, detail="Inactive or unknown user")
    return user


def require_roles(*roles):
    def check(user: User = Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user
    return check


@router.post("/bootstrap")
def bootstrap(body: UserCreate, db: Session = Depends(get_db)):
    if os.getenv("ALLOW_BOOTSTRAP_ADMIN") != "true" or db.scalar(select(User.id)) is not None:
        raise HTTPException(status_code=403, detail="Bootstrap disabled or users already exist")
    if body.role != "admin":
        raise HTTPException(status_code=400, detail="First account must be admin")
    user = User(email=body.email, password_hash=password_hash.hash(body.password), role="admin")
    db.add(user)
    db.commit()
    audit(db, user.email, "bootstrap_admin", "users")
    return {"created": True, "role": "admin"}


@router.post("/token")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username))
    if not user or not user.active or not password_hash.verify(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect credentials")
    expires = datetime.now(timezone.utc) + timedelta(seconds=TOKEN_TTL_SECONDS)
    encoded = jwt.encode(
        {"sub": user.email, "role": user.role, "iat": datetime.now(timezone.utc), "exp": expires},
        SECRET,
        algorithm=ALGORITHM,
    )
    audit(db, user.email, "login", "auth")
    return {"access_token": encoded, "token_type": "bearer", "expires_in": TOKEN_TTL_SECONDS}


@router.post("/users")
def create_user(
    body: UserCreate,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if body.role not in {"admin", "clinician", "analyst", "viewer"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(email=body.email, password_hash=password_hash.hash(body.password), role=body.role)
    db.add(user)
    db.commit()
    audit(db, admin.email, "create_user", body.email, request.client.host if request.client else "")
    return {"created": True, "email": user.email, "role": user.role}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "role": user.role}
