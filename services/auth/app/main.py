"""Auth microservice: registration, JWT issuance, admin verification."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from pydantic_settings import BaseSettings
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

admin_bearer = HTTPBearer(auto_error=True)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    admin_bootstrap_email: str | None = None
    admin_bootstrap_password: str | None = None
    profile_service_url: str = "http://profile-service:8002"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
engine = create_engine(
    settings.database_url.replace("postgresql://", "postgresql+psycopg://"),
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserORM(Base):
    __tablename__ = "auth_users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, nullable=False, default=False)
    is_admin = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


def migrate_schema() -> None:
    stmts = [
        "ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN NOT NULL DEFAULT false",
        "ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT false",
    ]
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))


def bootstrap_admin_user() -> None:
    email = (settings.admin_bootstrap_email or "").strip().lower()
    password = settings.admin_bootstrap_password
    if not email or not password:
        return
    db = SessionLocal()
    try:
        u = db.query(UserORM).filter(UserORM.email == email).first()
        hp = hash_password(password)
        if u:
            u.is_admin = True
            u.is_verified = True
            u.hashed_password = hp
        else:
            u = UserORM(
                email=email,
                hashed_password=hp,
                is_admin=True,
                is_verified=True,
            )
            db.add(u)
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrate_schema()
    bootstrap_admin_user()
    yield


app = FastAPI(title="Matrimonial Auth Service", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str

    class Config:
        from_attributes = True


class UserMeOut(BaseModel):
    id: int
    email: str
    is_verified: bool
    is_admin: bool

    class Config:
        from_attributes = True


class UserAdminListItem(BaseModel):
    id: int
    email: str
    is_verified: bool
    is_admin: bool
    created_at: datetime | None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class VerifyBody(BaseModel):
    verified: bool = True


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(sub: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": sub, "exp": expire, "role": role},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> int:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        sub = payload.get("sub")
        if sub is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
        return int(sub)
    except (JWTError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Could not validate credentials")


def require_admin_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(admin_bearer)],
    db: Session = Depends(get_db),
) -> UserORM:
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    if payload.get("role") != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin privileges required")
    uid = int(payload["sub"])
    user = db.get(UserORM, uid)
    if not user or not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin privileges required")
    return user


@app.post("/register", response_model=UserOut)
def register(body: UserCreate, db: Session = Depends(get_db)):
    if db.query(UserORM).filter(UserORM.email == body.email).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email already registered")
    user = UserORM(
        email=body.email,
        hashed_password=hash_password(body.password),
        is_verified=False,
        is_admin=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/token", response_model=Token)
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session = Depends(get_db)):
    user = db.query(UserORM).filter(UserORM.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    role = "admin" if user.is_admin else "user"
    token = create_access_token(str(user.id), role)
    return Token(access_token=token)


@app.get("/me", response_model=UserMeOut)
def me(user_id: Annotated[int, Depends(get_current_user_id)], db: Session = Depends(get_db)):
    user = db.get(UserORM, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


@app.get("/admin/users", response_model=list[UserAdminListItem])
def admin_list_users(
    db: Session = Depends(get_db),
    _admin: UserORM = Depends(require_admin_user),
):
    return db.query(UserORM).order_by(UserORM.id.asc()).all()


@app.get("/admin/users/{user_id}", response_model=UserMeOut)
def admin_get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: UserORM = Depends(require_admin_user),
):
    user = db.get(UserORM, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


@app.patch("/admin/users/{user_id}/verify", response_model=UserMeOut)
def admin_set_verified(
    user_id: int,
    body: VerifyBody,
    db: Session = Depends(get_db),
    _admin: UserORM = Depends(require_admin_user),
):
    user = db.get(UserORM, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.is_admin:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot change verification for admin accounts")
    user.is_verified = body.verified
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.delete("/admin/users/{user_id}")
async def admin_delete_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: UserORM = Depends(require_admin_user),
):
    user = db.get(UserORM, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.is_admin:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot delete admin accounts")
    if user.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot delete your own account")
    auth_header = request.headers.get("Authorization", "")
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.delete(
            f"{settings.profile_service_url.rstrip('/')}/admin/users/{user_id}",
            headers={"Authorization": auth_header},
        )
        if r.status_code >= 400 and r.status_code != 404:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Profile purge failed: {r.text}")
    db.delete(user)
    db.commit()
    return {"deleted": True, "user_id": user_id}


@app.get("/health")
def health():
    return {"status": "ok", "service": "auth"}
