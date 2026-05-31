"""Profile microservice: profiles, biodata upload, chat sessions, and connection requests."""
from __future__ import annotations

import io
import re
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from pypdf import PdfReader
from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Text, create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.biodata_questions import (
    BIODATA_QUESTIONS,
    infer_gender_from_answers,
    normalize_gender_literal,
    question_prompt,
)
from app.chat_biodata import (
    BASIC_INTRO_QUESTIONS,
    answers_for_display,
    build_bio_text_from_chat,
    map_chat_answers_to_profile_fields,
)
from app.email_users import (
    apply_answer_skip,
    compute_resume_steps,
    email_user_has_biodata,
    email_user_to_admin_dict,
    get_or_create_email_user,
    rag_user_id_for_email_user,
    backfill_email_users_from_sessions,
    sync_session_to_email_user,
)
from app.localized import (
    apply_locale_to_session,
    answers_for_display as localized_answers_for_display,
    basic_intro_questions,
    basic_question_prompt,
    basic_question_prompt_with_current,
    biodata_question_prompt_with_current,
    biodata_questions,
    chat_question_total,
    consent_prompt,
    first_chat_prompt,
    flow,
    pending_question_prompt_for_session,
    resolve_locale,
    thanks_email_message,
    welcome_back_message,
)
from app.question_engine import (
    apply_auto_skips,
    applicable_biodata_indices,
    biodata_is_complete,
    next_biodata_step_after,
)

app = FastAPI(title="Matrimonial Profile Service", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
security = HTTPBearer(auto_error=False)

REQUIRED_PROFILE_KEYS = [
    "gender",
    "religion",
    "district",
    "education",
    "occupation",
    "age_or_dob",
]


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    biodata_dir: str = "/data/biodata"
    rag_service_url: str = "http://rag-service:8003"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
Path(settings.biodata_dir).mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.database_url.replace("postgresql://", "postgresql+psycopg://"),
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class MatrimonialProfileORM(Base):
    __tablename__ = "matrimonial_profiles"

    user_id = Column(Integer, primary_key=True)
    gender = Column(String(32), nullable=True)
    religion = Column(String(64), nullable=True)
    district = Column(String(128), nullable=True)
    education = Column(String(256), nullable=True)
    occupation = Column(String(256), nullable=True)
    age_or_dob = Column(String(128), nullable=True)
    bio_raw_text = Column(Text, nullable=True)
    extra_json = Column(JSON, nullable=True, default=dict)
    biodata_filename = Column(String(512), nullable=True)
    biodata_stored_name = Column(String(512), nullable=True)
    biodata_mime = Column(String(128), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ChatSessionORM(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chat_token = Column(String(96), unique=True, nullable=False, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    email_user_id = Column(Integer, nullable=True, index=True)
    contact_email = Column(String(320), nullable=True, index=True)
    save_data_opt_in = Column(Boolean, nullable=True)
    basic_step = Column(Integer, nullable=False, default=0)
    prereq_step = Column(Integer, nullable=False, default=0)
    answers = Column(JSON, nullable=False, default=lambda: {})
    completed = Column(Boolean, nullable=False, default=False)
    return_choice_pending = Column(Boolean, nullable=False, default=False)
    biodata_update_pending = Column(Boolean, nullable=False, default=False)
    biodata_update_keys = Column(JSON, nullable=True)
    biodata_update_index = Column(Integer, nullable=False, default=0)
    locale = Column(String(8), nullable=False, default="en")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ChatMessageORM(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)
    content = Column(Text, nullable=False)
    meta_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ConnectionRequestORM(Base):
    __tablename__ = "connection_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    target_user_id = Column(Integer, nullable=False, index=True)
    note = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="pending")
    admin_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class EmailUserORM(Base):
    """One row per email — chat identity with or without registration."""

    __tablename__ = "email_users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(320), unique=True, nullable=False, index=True)
    auth_user_id = Column(Integer, nullable=True, index=True)
    is_verified = Column(Boolean, nullable=False, default=False)
    save_data_opt_in = Column(Boolean, nullable=True)
    gender = Column(String(32), nullable=True)
    religion = Column(String(64), nullable=True)
    district = Column(String(128), nullable=True)
    education = Column(String(256), nullable=True)
    occupation = Column(String(256), nullable=True)
    age_or_dob = Column(String(128), nullable=True)
    answers = Column(JSON, nullable=False, default=lambda: {})
    bio_raw_text = Column(Text, nullable=True)
    extra_json = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(bind=engine)

ANONYMOUS_RAG_USER_ID = -1

def migrate_profile_columns() -> None:
    stmts = [
        "ALTER TABLE matrimonial_profiles ADD COLUMN IF NOT EXISTS biodata_stored_name VARCHAR(512)",
        "ALTER TABLE matrimonial_profiles ADD COLUMN IF NOT EXISTS biodata_mime VARCHAR(128)",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS contact_email VARCHAR(320)",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS save_data_opt_in BOOLEAN",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS basic_step INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS email_user_id INTEGER",
        """
        CREATE TABLE IF NOT EXISTS email_users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(320) NOT NULL UNIQUE,
            auth_user_id INTEGER,
            is_verified BOOLEAN NOT NULL DEFAULT false,
            save_data_opt_in BOOLEAN,
            gender VARCHAR(32),
            religion VARCHAR(64),
            district VARCHAR(128),
            education VARCHAR(256),
            occupation VARCHAR(256),
            age_or_dob VARCHAR(128),
            answers JSONB NOT NULL DEFAULT '{}',
            bio_raw_text TEXT,
            extra_json JSONB DEFAULT '{}',
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_email_users_email ON email_users (email)",
        "CREATE INDEX IF NOT EXISTS ix_chat_sessions_email_user_id ON chat_sessions (email_user_id)",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS locale VARCHAR(8) NOT NULL DEFAULT 'en'",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS return_choice_pending BOOLEAN NOT NULL DEFAULT false",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS biodata_update_pending BOOLEAN NOT NULL DEFAULT false",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS biodata_update_keys JSONB",
        "ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS biodata_update_index INTEGER NOT NULL DEFAULT 0",
    ]
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))


migrate_profile_columns()

with SessionLocal() as _db:
    backfill_email_users_from_sessions(_db)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def decode_user_id(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> int:
    if not creds or creds.scheme.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")


def decode_admin_id(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> int:
    if not creds or creds.scheme.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("role") != "admin":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin only")
        sub = payload.get("sub")
        if sub is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
        return int(sub)
    except HTTPException:
        raise
    except (JWTError, TypeError, ValueError, KeyError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")


def optional_user_id(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> int | None:
    if not creds or creds.scheme.lower() != "bearer":
        return None
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        sub = payload.get("sub")
        if sub is None:
            return None
        return int(sub)
    except (JWTError, TypeError, ValueError):
        return None


def chat_token_header(
    x_chat_token: Annotated[str | None, Header(alias="X-Chat-Token")] = None,
) -> str:
    if not x_chat_token or not x_chat_token.strip():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing X-Chat-Token header")
    return x_chat_token.strip()


def get_session_for_token(db: Session, token: str) -> ChatSessionORM:
    s = db.query(ChatSessionORM).filter(ChatSessionORM.chat_token == token).first()
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown chat session")
    return s


def msg_to_dict(m: ChatMessageORM) -> dict[str, Any]:
    return {
        "id": m.id,
        "role": m.role,
        "content": m.content,
        "meta": m.meta_json,
        "created_at": m.created_at.isoformat() if m.created_at else "",
    }


def session_locale(s: ChatSessionORM) -> str:
    return getattr(s, "locale", None) or "en"


def sync_session_locale_from_header(
    db: Session,
    s: ChatSessionORM,
    x_locale: str | None,
    *,
    refresh_prompt: bool = False,
) -> str:
    """Apply X-Locale to session; optionally append the current question in the new language."""
    loc, changed = apply_locale_to_session(s, x_locale)
    if changed:
        s.updated_at = datetime.now(timezone.utc)
        db.add(s)
        if refresh_prompt:
            text = pending_question_prompt_for_session(s)
            if text:
                msg = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=text,
                    meta_json={"type": "locale_refresh"},
                    created_at=datetime.now(timezone.utc),
                )
                db.add(msg)
        db.commit()
        db.refresh(s)
    return loc


def validate_prereq_answer(
    step: int,
    text: str,
    locale: str = "en",
    answers: dict[str, Any] | None = None,
) -> tuple[str | None, str | None]:
    from app.question_engine import normalize_biodata_answer

    bio_qs = biodata_questions(locale)
    if step < 0 or step >= len(bio_qs):
        raw = text.strip()
        return (raw or None), None
    key = bio_qs[step]["key"]
    return normalize_biodata_answer(key, text, locale=locale, answers=answers)


def validate_email(text: str, locale: str = "en") -> tuple[str | None, str | None]:
    raw = text.strip().lower()
    if not raw:
        return None, flow(locale, "email_required")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", raw):
        return None, flow(locale, "email_invalid")
    return raw, None


def parse_yes_no(text: str) -> bool | None:
    value = text.strip().lower()
    yes_values = {"yes", "y", "sure", "ok", "okay", "save", "agree", "হ্যাঁ", "হ্য", "ha", "haan"}
    no_values = {"no", "n", "nope", "dont save", "do not save", "skip", "না", "na"}
    if value in yes_values:
        return True
    if value in no_values:
        return False
    return None


def parse_return_choice(text: str) -> str | None:
    """Return 'matches', 'update', or None for the returning-user menu."""
    value = text.strip().lower()
    if not value:
        return None
    match_phrases = (
        "matches",
        "match",
        "see matches",
        "show matches",
        "view matches",
        "find matches",
        "get matches",
        "suggested matches",
        "profiles",
        "ম্যাচ",
        "মিল",
        "ম্যাচ দেখ",
        "ম্যাচ দেখুন",
        "মিল দেখ",
        "মিল দেখুন",
        "প্রোফাইল",
    )
    update_phrases = (
        "update",
        "update all",
        "update info",
        "update my info",
        "review",
        "edit",
        "edit biodata",
        "change",
        "revise",
        "আপডেট",
        "সব আপডেট",
        "তথ্য আপডেট",
        "সংশোধন",
        "বদল",
    )
    if value in {"1", "matches", "match"} or any(value == p for p in match_phrases):
        if value not in update_phrases and value not in {"update", "2"}:
            return "matches"
    if any(p in value for p in match_phrases if len(p) > 6 and p in value):
        if value not in update_phrases and value not in {"update", "2"}:
            return "matches"
    if value in {"2", "update"} or any(value == p for p in update_phrases):
        return "update"
    return None


def build_chat_query_text(answers: dict[str, Any]) -> str:
    lines: list[str] = []
    for q in BIODATA_QUESTIONS:
        v = answers.get(q["key"])
        if v and str(v).strip():
            lines.append(f"{q['prompt']}: {str(v).strip()}")
    return "\n".join(lines)


async def run_chat_matches(
    db: Session,
    answers: dict[str, Any],
    *,
    viewer_verified: bool = False,
    locale: str = "en",
) -> list[dict[str, Any]]:
    from app.match_display import build_match_card

    query_text = build_chat_query_text(answers)
    if len(query_text.strip()) < 12:
        query_text = query_text + "\n" + " ".join(str(v) for v in answers.values() if v)
    if not query_text.strip():
        query_text = "Bangladesh matrimonial"
    gender = infer_gender_from_answers(answers)
    payload = {
        "user_id": ANONYMOUS_RAG_USER_ID,
        "query_text": query_text,
        "top_k": 15,
        "requester_gender": gender,
        "exclude_self": False,
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(f"{settings.rag_service_url.rstrip('/')}/similar", json=payload)
    if r.status_code >= 400:
        return []
    hits = (r.json() or {}).get("hits") or []
    return [
        build_match_card(
            db,
            int(h.get("user_id")),
            float(h.get("score", 0)),
            viewer_verified=viewer_verified,
            locale=locale,
        )
        for h in hits
    ]


def row_to_dict(p: MatrimonialProfileORM) -> dict[str, Any]:
    return {
        "gender": p.gender,
        "religion": p.religion,
        "district": p.district,
        "education": p.education,
        "occupation": p.occupation,
        "age_or_dob": p.age_or_dob,
        "extra": p.extra_json or {},
    }


def infer_from_text(text: str) -> dict[str, str | None]:
    """Lightweight heuristics; replace with LLM extraction in production."""
    t = text.lower()
    out: dict[str, str | None] = {
        "gender": None,
        "religion": None,
        "district": None,
        "education": None,
        "occupation": None,
        "age_or_dob": None,
    }
    if re.search(r"\b(male|পুরুষ|bridegroom|groom)\b", t):
        out["gender"] = "male"
    elif re.search(r"\b(female|মহিলা|bride)\b", t):
        out["gender"] = "female"
    m = re.search(r"(islam|hindu|christian|buddhist|muslim)", t)
    if m:
        out["religion"] = m.group(1).title()
    for d in ("dhaka", "chattogram", "chittagong", "sylhet", "rajshahi", "khulna", "barishal", "rangpur", "mymensingh"):
        if d in t:
            out["district"] = d.title()
            break
    m = re.search(r"(bsc|msc|mba|phd|hsc|ssc|honou?rs|degree)", t)
    if m:
        out["education"] = m.group(1).upper()
    m = re.search(r"(engineer|teacher|doctor|business|govt|private job|freelancer)", t)
    if m:
        out["occupation"] = m.group(1).title()
    m = re.search(r"(\b(19|20)\d{2}\b|\bage\s*[:=]?\s*\d{1,2}\b|\b\d{1,2}\s*years?\b)", t)
    if m:
        out["age_or_dob"] = m.group(0).strip()
    return out


def missing_keys(structured: dict[str, Any]) -> list[str]:
    missing = []
    for k in REQUIRED_PROFILE_KEYS:
        v = structured.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            missing.append(k)
    return missing


async def rag_ingest(user_id: int, text: str, gender: str | None) -> None:
    payload = {"user_id": user_id, "text": text, "gender": gender}
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(f"{settings.rag_service_url.rstrip('/')}/ingest", json=payload)
        if r.status_code >= 400:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"RAG ingest failed: {r.text}")


async def rag_delete(user_id: int) -> None:
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.delete(f"{settings.rag_service_url.rstrip('/')}/users/{user_id}")
        if r.status_code >= 400 and r.status_code != 404:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"RAG delete failed: {r.text}")


async def rag_ingest_email_user(eu: EmailUserORM) -> None:
    from app.match_display import build_public_rag_text

    if eu.save_data_opt_in is False:
        return
    text = build_public_rag_text(eu.answers or {})
    if not text.strip() and eu.bio_raw_text:
        text = eu.bio_raw_text
    if not text.strip():
        return
    uid = eu.auth_user_id if eu.auth_user_id else rag_user_id_for_email_user(eu.id)
    await rag_ingest(uid, text, eu.gender)


async def sync_chat_session_to_profile(db: Session, sess: ChatSessionORM, target_user_id: int | None = None) -> int:
    """Copy chat answers into a user's matrimonial profile and re-index RAG."""
    uid = target_user_id or sess.user_id
    if not uid:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No user linked to this chat session")
    answers = dict(sess.answers or {})
    p = get_or_create_profile(db, uid)
    mapped = map_chat_answers_to_profile_fields(answers)
    for field, val in mapped.items():
        setattr(p, field, val)
    bio = build_bio_text_from_chat(answers, contact_email=sess.contact_email)
    if bio.strip():
        p.bio_raw_text = bio
    extra = dict(p.extra_json or {})
    extra["chat_biodata"] = answers
    extra["chat_session_id"] = sess.id
    if sess.contact_email:
        extra["contact_email"] = sess.contact_email
    p.extra_json = extra
    p.updated_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()
    db.refresh(p)
    from app.match_display import build_public_rag_text

    rag_text = build_public_rag_text(answers) or (p.bio_raw_text or "")
    if rag_text.strip():
        await rag_ingest(uid, rag_text, p.gender)
    if sess.email_user_id:
        eu = sync_session_to_email_user(db, sess)
        if eu:
            await rag_ingest_email_user(eu)
    return uid


def _offer_return_choice(s: ChatSessionORM, out_new: list, db: Session) -> None:
    loc = session_locale(s)
    s.completed = True
    s.return_choice_pending = True
    msg = ChatMessageORM(
        session_id=s.id,
        role="assistant",
        content=flow(loc, "return_choice"),
        meta_json={"type": "return_choice"},
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    out_new.append(msg)


def _clear_biodata_update_state(s: ChatSessionORM) -> None:
    s.biodata_update_pending = False
    s.biodata_update_keys = None
    s.biodata_update_index = 0


def _start_biodata_update(
    s: ChatSessionORM,
    out_new: list,
    db: Session,
    *,
    preset_keys: list[str] | None = None,
) -> None:
    from app.biodata_update import update_value_prompt, update_what_prompt

    loc = session_locale(s)
    ans = dict(s.answers or {})
    s.completed = True
    s.return_choice_pending = False
    _clear_biodata_update_state(s)
    s.biodata_update_pending = True

    if preset_keys:
        s.biodata_update_keys = preset_keys
        s.biodata_update_index = 0
        msg = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=update_value_prompt(preset_keys[0], ans, loc),
            meta_json={"type": "biodata_update_value", "field": preset_keys[0]},
            created_at=datetime.now(timezone.utc),
        )
    else:
        s.biodata_update_keys = []
        s.biodata_update_index = 0
        msg = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=update_what_prompt(loc),
            meta_json={"type": "biodata_update_pick"},
            created_at=datetime.now(timezone.utc),
        )
    db.add(msg)
    out_new.append(msg)


def _finish_biodata_update(
    s: ChatSessionORM,
    out_new: list,
    db: Session,
    *,
    applied: list[tuple[str, str]],
) -> None:
    from app.biodata_update import format_applied_summary

    loc = session_locale(s)
    _clear_biodata_update_state(s)
    s.completed = True
    s.return_choice_pending = True
    sync_session_to_email_user(db, s)
    msg = ChatMessageORM(
        session_id=s.id,
        role="assistant",
        content=format_applied_summary(applied, loc),
        meta_json={"type": "biodata_update_done"},
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    out_new.append(msg)


async def _handle_biodata_update_turn(
    s: ChatSessionORM,
    raw: str,
    out_new: list,
    db: Session,
    *,
    loc: str,
) -> None:
    from app.biodata_update import (
        apply_field_updates,
        resolve_update_fields,
        update_value_prompt,
        update_what_prompt,
    )

    text = raw.strip()
    lower = text.lower()

    cancel_phrases = (
        "cancel",
        "back",
        "stop",
        "never mind",
        "nevermind",
        "বাতিল",
        "ফিরে",
        "থাম",
    )
    if lower in cancel_phrases or any(p in lower for p in cancel_phrases):
        _clear_biodata_update_state(s)
        s.return_choice_pending = True
        reply = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=flow(loc, "update_cancelled") + "\n\n" + flow(loc, "return_choice"),
            meta_json={"type": "return_choice"},
            created_at=datetime.now(timezone.utc),
        )
        db.add(reply)
        out_new.append(reply)
        return

    choice = parse_return_choice(text)
    if choice == "matches":
        _clear_biodata_update_state(s)
        await _deliver_matches(s, out_new, db)
        return
    if choice == "update":
        _start_biodata_update(s, out_new, db)
        return

    ans = dict(s.answers or {})
    queue: list[str] = list(s.biodata_update_keys or [])
    idx = int(s.biodata_update_index or 0)

    # Phase 1: user names field(s) to update
    if not queue:
        keys = resolve_update_fields(text, loc)
        if not keys:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=flow(loc, "update_field_unclear") + "\n\n" + update_what_prompt(loc),
                meta_json={"type": "biodata_update_pick"},
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
            return
        s.biodata_update_keys = keys
        s.biodata_update_index = 0
        q = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=update_value_prompt(keys[0], ans, loc),
            meta_json={"type": "biodata_update_value", "field": keys[0]},
            created_at=datetime.now(timezone.utc),
        )
        db.add(q)
        out_new.append(q)
        return

    # Phase 2: collect new value for current field
    key = queue[idx]
    cur = ans.get(key)
    val, skip_err = apply_answer_skip(text, cur, loc)
    if skip_err:
        reply = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=skip_err,
            meta_json=None,
            created_at=datetime.now(timezone.utc),
        )
        db.add(reply)
        out_new.append(reply)
        return

    if lower not in ("skip", "keep", "same", "next"):
        val, err = validate_answer_for_key(key, val or text, locale=loc, answers=ans)
        if err:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=err,
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
            return

    if val is None:
        return

    apply_field_updates(ans, key, val)
    s.answers = ans
    s.biodata_update_index = idx + 1

    if s.biodata_update_index < len(queue):
        next_key = queue[s.biodata_update_index]
        sync_session_to_email_user(db, s)
        partial = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=update_value_prompt(next_key, ans, loc),
            meta_json={"type": "biodata_update_value", "field": next_key},
            created_at=datetime.now(timezone.utc),
        )
        db.add(partial)
        out_new.append(partial)
        return

    applied = [(k, str(ans.get(k, "")).strip()) for k in queue if ans.get(k) is not None]
    sync_session_to_email_user(db, s)
    eu = db.get(EmailUserORM, s.email_user_id) if s.email_user_id else None
    if eu and eu.save_data_opt_in:
        await rag_ingest_email_user(eu)
    if s.save_data_opt_in and s.user_id:
        await sync_chat_session_to_profile(db, s)
    _finish_biodata_update(s, out_new, db, applied=applied)


def validate_answer_for_key(
    key: str,
    raw: str,
    *,
    locale: str = "en",
    answers: dict[str, Any] | None = None,
) -> tuple[str | None, str | None]:
    from app.biodata_update import validate_answer_for_key as _validate

    return _validate(key, raw, locale=locale, answers=answers)


async def _deliver_matches(s: ChatSessionORM, out_new: list, db: Session) -> None:
    loc = session_locale(s)
    ans = dict(s.answers or {})
    s.completed = True
    s.return_choice_pending = False
    eu = sync_session_to_email_user(db, s)
    if eu and eu.save_data_opt_in:
        await rag_ingest_email_user(eu)
    if s.save_data_opt_in and s.user_id:
        await sync_chat_session_to_profile(db, s)
    cards = await run_chat_matches(
        db,
        ans,
        viewer_verified=_session_email_verified(db, s),
        locale=loc,
    )
    am = ChatMessageORM(
        session_id=s.id,
        role="assistant",
        content=flow(loc, "matches_summary"),
        meta_json={"type": "matches", "cards": cards},
        created_at=datetime.now(timezone.utc),
    )
    db.add(am)
    out_new.append(am)


def _continue_after_consent(s: ChatSessionORM, out_new: list, db: Session, *, consent: bool) -> None:
    loc = session_locale(s)
    lead = ChatMessageORM(
        session_id=s.id,
        role="assistant",
        content=flow(loc, "consent_yes_lead") if consent else flow(loc, "consent_no_lead"),
        meta_json=None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(lead)
    out_new.append(lead)
    ans = s.answers or {}
    if biodata_is_complete(ans):
        _offer_return_choice(s, out_new, db)
    elif email_user_has_biodata(ans):
        _append_next_question(s, out_new, db)
    else:
        q0 = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=basic_question_prompt(0, loc),
            meta_json=None,
            created_at=datetime.now(timezone.utc),
        )
        db.add(q0)
        out_new.append(q0)


def after_email_linked(db: Session, s: ChatSessionORM, eu: EmailUserORM, out_new: list) -> None:
    """Attach session to email user and resume or start collection."""
    loc = session_locale(s)
    s.email_user_id = eu.id
    s.contact_email = eu.email
    returning = email_user_has_biodata(eu.answers)
    if returning:
        s.answers = dict(eu.answers or {})
        if eu.save_data_opt_in is not None:
            s.save_data_opt_in = eu.save_data_opt_in
        compute_resume_steps(s)
        welcome = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=welcome_back_message(eu.email, eu.is_verified, loc),
            meta_json={"type": "returning_user"},
            created_at=datetime.now(timezone.utc),
        )
        db.add(welcome)
        out_new.append(welcome)
        if s.save_data_opt_in is None:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=consent_prompt(loc),
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
            return
        if biodata_is_complete(s.answers or {}):
            _offer_return_choice(s, out_new, db)
        else:
            _append_next_question(s, out_new, db)
    else:
        reply = ChatMessageORM(
            session_id=s.id,
            role="assistant",
            content=thanks_email_message(eu.email, loc),
            meta_json=None,
            created_at=datetime.now(timezone.utc),
        )
        db.add(reply)
        out_new.append(reply)


def _append_next_question(s: ChatSessionORM, out_new: list, db: Session) -> None:
    loc = session_locale(s)
    ans = s.answers or {}
    basic_qs = basic_intro_questions(loc)
    if s.basic_step < len(basic_qs):
        qtext = basic_question_prompt_with_current(s.basic_step, ans, loc)
    elif not biodata_is_complete(ans):
        qtext = biodata_question_prompt_with_current(s.prereq_step, ans, loc)
    else:
        _offer_return_choice(s, out_new, db)
        return
    msg = ChatMessageORM(
        session_id=s.id,
        role="assistant",
        content=qtext,
        meta_json=None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    out_new.append(msg)


def purge_user_profile_data(db: Session, user_id: int) -> None:
    """Remove profile row, biodata files, and chat sessions for a user."""
    p = db.get(MatrimonialProfileORM, user_id)
    path = resolve_biodata_disk_path(p, user_id)
    if path and path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
    if p:
        db.delete(p)
    sessions = db.query(ChatSessionORM).filter(ChatSessionORM.user_id == user_id).all()
    for s in sessions:
        db.delete(s)
    db.commit()


class ProfilePatch(BaseModel):
    gender: str | None = None
    religion: str | None = None
    district: str | None = None
    education: str | None = None
    occupation: str | None = None
    age_or_dob: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class OnboardingAnswers(BaseModel):
    answers: dict[str, str]


class ChatPostBody(BaseModel):
    content: str = Field(..., min_length=1, max_length=8000)


class ConnectionCreateBody(BaseModel):
    target_user_id: int
    note: str | None = Field(None, max_length=2000)


class AdminConnectionPatch(BaseModel):
    status: str
    admin_note: str | None = Field(None, max_length=4000)


class AdminProfilePatch(BaseModel):
    gender: str | None = None
    religion: str | None = None
    district: str | None = None
    education: str | None = None
    occupation: str | None = None
    age_or_dob: str | None = None
    bio_raw_text: str | None = None
    chat_biodata: dict[str, str] | None = None
    reindex_rag: bool = True


class AdminChatSessionPatch(BaseModel):
    contact_email: str | None = None
    user_id: int | None = None
    answers: dict[str, str] | None = None
    completed: bool | None = None
    sync_to_profile: bool = False


class AdminEmailUserPatch(BaseModel):
    is_verified: bool | None = None
    save_data_opt_in: bool | None = None
    gender: str | None = None
    religion: str | None = None
    district: str | None = None
    education: str | None = None
    occupation: str | None = None
    age_or_dob: str | None = None
    bio_raw_text: str | None = None
    answers: dict[str, str] | None = None
    reindex_rag: bool = True


class EmailVerifyBody(BaseModel):
    verified: bool


def get_or_create_profile(db: Session, user_id: int) -> MatrimonialProfileORM:
    p = db.get(MatrimonialProfileORM, user_id)
    if not p:
        p = MatrimonialProfileORM(user_id=user_id, extra_json={})
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


@app.get("/health")
def health():
    return {"status": "ok", "service": "profile"}


@app.get("/profiles/me")
def get_me(user_id: Annotated[int, Depends(decode_user_id)], db: Session = Depends(get_db)):
    p = get_or_create_profile(db, user_id)
    structured = row_to_dict(p)
    missing = missing_keys(structured)
    step = 1
    if p.biodata_filename or (p.bio_raw_text and len((p.bio_raw_text or "").strip()) > 50):
        step = 2
    if not missing:
        step = 3
    return {
        "profile": structured,
        "bio_preview": (p.bio_raw_text or "")[:2000],
        "biodata_filename": p.biodata_filename,
        "missing_fields": missing,
        "onboarding_step": step,
    }


@app.patch("/profiles/me")
async def patch_me(
    body: ProfilePatch,
    user_id: Annotated[int, Depends(decode_user_id)],
    db: Session = Depends(get_db),
):
    p = get_or_create_profile(db, user_id)
    for field in (
        "gender",
        "religion",
        "district",
        "education",
        "occupation",
        "age_or_dob",
    ):
        val = getattr(body, field)
        if val is not None:
            setattr(p, field, val)
    if body.extra:
        merged = {**(p.extra_json or {}), **body.extra}
        p.extra_json = merged
    p.updated_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()
    db.refresh(p)
    structured = row_to_dict(p)
    missing = missing_keys(structured)
    if not missing and p.bio_raw_text:
        await rag_ingest(user_id, p.bio_raw_text, p.gender)
    return {"profile": structured, "missing_fields": missing}


def _biodata_root() -> Path:
    return Path(settings.biodata_dir).resolve()


def _safe_stored_path(root: Path, target_id: int, stored: str | None) -> Path | None:
    if not stored:
        return None
    if "/" in stored or "\\" in stored or ".." in stored:
        return None
    base = Path(stored).name
    if not base.startswith(f"{target_id}_"):
        return None
    candidate = (root / base).resolve()
    if candidate.is_file() and candidate.parent == root:
        return candidate
    return None


def resolve_biodata_disk_path(p: MatrimonialProfileORM | None, target_id: int) -> Path | None:
    root = _biodata_root()
    if p and getattr(p, "biodata_stored_name", None):
        hit = _safe_stored_path(root, target_id, p.biodata_stored_name)
        if hit:
            return hit
    try:
        matches = list(root.glob(f"{target_id}_*.pdf")) + list(root.glob(f"{target_id}_*.txt"))
    except OSError:
        return None
    matches.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    for c in matches:
        try:
            rp = c.resolve()
            if c.is_file() and rp.parent == root:
                return rp
        except OSError:
            continue
    return None


def extract_text_from_pdf(data: bytes) -> tuple[str, str]:
    """Return (text, method_tag). Prefer PyMuPDF; fall back to pypdf."""
    notes: list[str] = []
    text = ""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(stream=data, filetype="pdf")
        try:
            buf: list[str] = []
            for i in range(doc.page_count):
                buf.append(doc.load_page(i).get_text("text") or "")
            text = "\n".join(buf).strip()
            if text:
                notes.append("pymupdf")
        finally:
            doc.close()
    except Exception as e:
        notes.append(f"pymupdf:{type(e).__name__}")
    if len(text) < 40:
        try:
            reader = PdfReader(io.BytesIO(data))
            alt = "\n".join((pg.extract_text() or "") for pg in reader.pages).strip()
            if len(alt) > len(text):
                text = alt
                notes.append("pypdf_longer")
            elif not text:
                text = alt
                notes.append("pypdf")
        except Exception as e:
            notes.append(f"pypdf:{type(e).__name__}")
    return text, "+".join(notes) if notes else "none"


def extract_text_from_upload(filename: str, data: bytes) -> tuple[str, str]:
    lower = (filename or "").lower()
    if lower.endswith(".txt"):
        return data.decode("utf-8", errors="replace"), "utf8_txt"
    if lower.endswith(".pdf"):
        text, method = extract_text_from_pdf(data)
        if len(text.strip()) < 40:
            text = (
                text
                + "\n\n[PDF: little text was extracted automatically. The original file is shown in the admin review.]"
            ).strip()
        return text, method
    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Supported formats: .txt, .pdf")


@app.post("/biodata/upload")
async def upload_biodata(
    user_id: Annotated[int, Depends(decode_user_id)],
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
):
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Max 5MB")
    lower = (file.filename or "").lower()
    text, extract_method = extract_text_from_upload(file.filename or "bio.txt", raw)
    ext = Path(file.filename or "bio").suffix or ".txt"
    safe = f"{user_id}_{uuid.uuid4().hex}{ext}"
    path = Path(settings.biodata_dir) / safe
    path.write_bytes(raw)

    mime = file.content_type
    if not mime:
        mime = "application/pdf" if lower.endswith(".pdf") else "text/plain"

    p = get_or_create_profile(db, user_id)
    inferred = infer_from_text(text)
    for k, v in inferred.items():
        if v and getattr(p, k) is None:
            setattr(p, k, v)
    p.bio_raw_text = (p.bio_raw_text or "") + "\n\n" + text if p.bio_raw_text else text
    p.biodata_filename = file.filename
    p.biodata_stored_name = safe
    p.biodata_mime = mime
    ex = dict(p.extra_json or {})
    ex["biodata_extraction"] = {
        "engine": extract_method,
        "chars": len(text),
        "weak": len(text.strip()) < 80,
    }
    p.extra_json = ex
    p.updated_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()
    db.refresh(p)

    structured = row_to_dict(p)
    missing = missing_keys(structured)
    if not missing:
        await rag_ingest(user_id, p.bio_raw_text or text, p.gender)

    return {
        "stored_as": safe,
        "chars_extracted": len(text),
        "missing_fields": missing,
        "onboarding_step": 3 if not missing else 2,
    }


@app.post("/onboarding/answers")
async def save_answers(
    body: OnboardingAnswers,
    user_id: Annotated[int, Depends(decode_user_id)],
    db: Session = Depends(get_db),
):
    p = get_or_create_profile(db, user_id)
    key_map = {
        "gender": "gender",
        "religion": "religion",
        "district": "district",
        "education": "education",
        "occupation": "occupation",
        "age_or_dob": "age_or_dob",
    }
    for k, col in key_map.items():
        if k in body.answers and body.answers[k].strip():
            setattr(p, col, body.answers[k].strip())
    p.updated_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()
    db.refresh(p)
    structured = row_to_dict(p)
    missing = missing_keys(structured)
    if not missing and (p.bio_raw_text or "").strip():
        await rag_ingest(user_id, p.bio_raw_text, p.gender)
    return {"profile": structured, "missing_fields": missing, "ready_for_matching": not missing}


@app.get("/internal/list-for-matching")
def list_for_matching(
    user_id: int = Query(..., description="Requesting user; excluded from results"),
    db: Session = Depends(get_db),
):
    """Called by matching service (internal); in production protect with shared secret."""
    rows = db.query(MatrimonialProfileORM).filter(MatrimonialProfileORM.user_id != user_id).all()
    return [
        {
            "user_id": r.user_id,
            "gender": r.gender,
            "religion": r.religion,
            "district": r.district,
            "education": r.education,
            "occupation": r.occupation,
            "age_or_dob": r.age_or_dob,
        }
        for r in rows
    ]


class MatchCardsFromHitsBody(BaseModel):
    hits: list[dict[str, Any]]
    viewer_verified: bool = False
    locale: str = "en"


@app.post("/internal/match-cards")
def internal_match_cards(body: MatchCardsFromHitsBody, db: Session = Depends(get_db)):
    from app.match_display import build_match_card

    return [
        build_match_card(
            db,
            int(h["user_id"]),
            float(h.get("score", 0)),
            viewer_verified=body.viewer_verified,
            locale=body.locale,
        )
        for h in body.hits
    ]


@app.get("/internal/profile/{uid}")
def internal_profile(uid: int, db: Session = Depends(get_db)):
    p = db.get(MatrimonialProfileORM, uid)
    if not p:
        return None
    return row_to_dict(p) | {"user_id": p.user_id, "bio_raw_text": p.bio_raw_text or ""}


@app.get("/admin/users/{target_id}/biodata-file")
def admin_serve_biodata_file(
    target_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    """Serve the original uploaded file for inline PDF viewing (admin only)."""
    p = db.get(MatrimonialProfileORM, target_id)
    path = resolve_biodata_disk_path(p, target_id)
    if not path or not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No biodata file on disk")
    mime = (p.biodata_mime if p else None) or (
        "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain; charset=utf-8"
    )
    fname = (p.biodata_filename if p and p.biodata_filename else path.name).replace('"', "")
    return FileResponse(
        path,
        media_type=mime,
        filename=fname or path.name,
        headers={"Content-Disposition": f'inline; filename="{fname or path.name}"'},
    )


@app.get("/admin/users/{target_id}/record")
def admin_get_user_profile_record(
    target_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    """Full matrimonial row including biodata text; admin JWT required."""
    p = db.get(MatrimonialProfileORM, target_id)
    disk = resolve_biodata_disk_path(p, target_id) if p else resolve_biodata_disk_path(None, target_id)
    has_file = disk is not None and disk.is_file()
    kind = "none"
    if has_file:
        kind = "pdf" if disk.suffix.lower() == ".pdf" else "txt"

    if not p:
        return {
            "user_id": target_id,
            "has_profile": False,
            "gender": None,
            "religion": None,
            "district": None,
            "education": None,
            "occupation": None,
            "age_or_dob": None,
            "extra": {},
            "biodata_filename": None,
            "biodata_stored_name": None,
            "biodata_mime": None,
            "bio_raw_text": "",
            "updated_at": None,
            "has_biodata_file": has_file,
            "biodata_kind": kind,
            "chat_biodata": None,
            "chat_biodata_display": [],
            "contact_email": None,
            "chat_session_id": None,
        }
    extra = p.extra_json or {}
    chat_bio = extra.get("chat_biodata") if isinstance(extra.get("chat_biodata"), dict) else {}
    return {
        "user_id": p.user_id,
        "has_profile": True,
        "gender": p.gender,
        "religion": p.religion,
        "district": p.district,
        "education": p.education,
        "occupation": p.occupation,
        "age_or_dob": p.age_or_dob,
        "extra": extra,
        "chat_biodata": chat_bio or None,
        "chat_biodata_display": answers_for_display(chat_bio, include_empty=bool(chat_bio)),
        "contact_email": extra.get("contact_email"),
        "chat_session_id": extra.get("chat_session_id"),
        "biodata_filename": p.biodata_filename,
        "biodata_stored_name": p.biodata_stored_name,
        "biodata_mime": p.biodata_mime,
        "bio_raw_text": p.bio_raw_text or "",
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "has_biodata_file": has_file,
        "biodata_kind": kind,
    }


@app.post("/chat/sessions")
async def chat_create_session(
    db: Session = Depends(get_db),
    uid: int | None = Depends(optional_user_id),
    x_locale: Annotated[str | None, Header(alias="X-Locale")] = None,
):
    """Start a chat session (anonymous allowed). Optional Bearer links messages to a user account."""
    loc = resolve_locale(x_locale)
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    sess = ChatSessionORM(
        chat_token=token,
        user_id=uid,
        contact_email=None,
        save_data_opt_in=None,
        basic_step=0,
        prereq_step=0,
        answers={},
        completed=False,
        return_choice_pending=False,
        locale=loc,
        created_at=now,
        updated_at=now,
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    first = first_chat_prompt(loc)
    m = ChatMessageORM(session_id=sess.id, role="assistant", content=first, meta_json=None, created_at=now)
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"session_id": sess.id, "chat_token": token, "locale": loc, "messages": [msg_to_dict(m)]}


@app.get("/chat/sessions/current")
def chat_get_current(
    db: Session = Depends(get_db),
    chat_token: str = Depends(chat_token_header),
    x_locale: Annotated[str | None, Header(alias="X-Locale")] = None,
):
    s = get_session_for_token(db, chat_token)
    loc = sync_session_locale_from_header(db, s, x_locale, refresh_prompt=True)
    msgs = (
        db.query(ChatMessageORM)
        .filter(ChatMessageORM.session_id == s.id)
        .order_by(ChatMessageORM.id.asc())
        .all()
    )
    return {
        "session_id": s.id,
        "locale": loc,
        "completed": s.completed,
        "contact_email": s.contact_email,
        "email_user_id": s.email_user_id,
        "is_verified": _session_email_verified(db, s),
        "save_data_opt_in": s.save_data_opt_in,
        "basic_step": s.basic_step,
        "prereq_step": s.prereq_step,
        "question_total": chat_question_total(s.answers, loc),
        "messages": [msg_to_dict(m) for m in msgs],
    }


def _session_email_verified(db: Session, s: ChatSessionORM) -> bool:
    if not s.email_user_id:
        return False
    eu = db.get(EmailUserORM, s.email_user_id)
    return bool(eu and eu.is_verified)


@app.post("/chat/sessions/current/messages")
async def chat_post_message(
    body: ChatPostBody,
    db: Session = Depends(get_db),
    chat_token: str = Depends(chat_token_header),
    x_locale: Annotated[str | None, Header(alias="X-Locale")] = None,
):
    s = get_session_for_token(db, chat_token)
    loc = sync_session_locale_from_header(db, s, x_locale, refresh_prompt=False)
    basic_qs = basic_intro_questions(loc)
    bio_qs = biodata_questions(loc)
    now = datetime.now(timezone.utc)
    user_msg = ChatMessageORM(
        session_id=s.id,
        role="user",
        content=body.content.strip(),
        meta_json=None,
        created_at=now,
    )
    db.add(user_msg)
    db.flush()

    out_new: list[ChatMessageORM] = [user_msg]

    if getattr(s, "biodata_update_pending", False):
        await _handle_biodata_update_turn(s, body.content.strip(), out_new, db, loc=loc)
        s.updated_at = datetime.now(timezone.utc)
        db.add(s)
        db.commit()
        for m in out_new:
            db.refresh(m)
        return {"messages": [msg_to_dict(m) for m in out_new]}

    if s.return_choice_pending:
        choice = parse_return_choice(body.content)
        if choice == "matches":
            await _deliver_matches(s, out_new, db)
        elif choice == "update":
            _start_biodata_update(s, out_new, db)
        else:
            from app.biodata_update import resolve_update_fields

            keys = resolve_update_fields(body.content.strip(), loc)
            if keys:
                _start_biodata_update(s, out_new, db, preset_keys=keys)
            else:
                reply = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=flow(loc, "return_choice_unclear"),
                    meta_json=None,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(reply)
                out_new.append(reply)
    elif s.completed:
        choice = parse_return_choice(body.content)
        if choice == "update":
            _start_biodata_update(s, out_new, db)
        elif choice == "matches":
            await _deliver_matches(s, out_new, db)
        else:
            from app.biodata_update import resolve_update_fields

            keys = resolve_update_fields(body.content.strip(), loc)
            if keys:
                _start_biodata_update(s, out_new, db, preset_keys=keys)
            else:
                reply = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=flow(loc, "return_choice"),
                    meta_json={"type": "return_choice"},
                    created_at=datetime.now(timezone.utc),
                )
                db.add(reply)
                out_new.append(reply)
    elif biodata_is_complete(dict(s.answers or {})) and s.basic_step >= len(basic_qs):
        _offer_return_choice(s, out_new, db)
    elif not s.contact_email:
        email, err = validate_email(body.content, loc)
        if err:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=err,
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
        else:
            eu = get_or_create_email_user(db, email, auth_user_id=s.user_id)
            after_email_linked(db, s, eu, out_new)
    elif s.save_data_opt_in is None:
        consent = parse_yes_no(body.content)
        if consent is None:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=flow(loc, "yes_no_required"),
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
        else:
            s.save_data_opt_in = consent
            if s.email_user_id:
                eu = db.get(EmailUserORM, s.email_user_id)
                if eu:
                    eu.save_data_opt_in = consent
                    eu.updated_at = datetime.now(timezone.utc)
                    db.add(eu)
            _continue_after_consent(s, out_new, db, consent=consent)
    elif s.basic_step < len(basic_qs):
        raw = body.content.strip()
        ans = dict(s.answers or {})
        cur = ans.get(basic_qs[s.basic_step]["key"])
        val, skip_err = apply_answer_skip(raw, cur, loc)
        if skip_err:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=skip_err,
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
        elif not val:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=flow(loc, "basic_required"),
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
        else:
            ans[basic_qs[s.basic_step]["key"]] = val
            s.answers = ans
            s.basic_step += 1
            sync_session_to_email_user(db, s)
            if s.basic_step < len(basic_qs):
                nxt = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=basic_question_prompt_with_current(s.basic_step, ans, loc),
                    meta_json=None,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(nxt)
                out_new.append(nxt)
            else:
                applicable = applicable_biodata_indices(ans)
                s.prereq_step = applicable[0] if applicable else 0
                intro = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=flow(loc, "biodata_intro"),
                    meta_json=None,
                    created_at=datetime.now(timezone.utc),
                )
                q1 = ChatMessageORM(
                    session_id=s.id,
                    role="assistant",
                    content=biodata_question_prompt_with_current(s.prereq_step, ans, loc),
                    meta_json=None,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(intro)
                db.add(q1)
                out_new.extend([intro, q1])
    else:
        raw = body.content.strip()
        ans = dict(s.answers or {})
        cur = ans.get(bio_qs[s.prereq_step]["key"])
        val, skip_err = apply_answer_skip(raw, cur, loc)
        if skip_err:
            reply = ChatMessageORM(
                session_id=s.id,
                role="assistant",
                content=skip_err,
                meta_json=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(reply)
            out_new.append(reply)
        else:
            if raw.lower() not in ("skip", "keep", "same", "next"):
                val, err = validate_prereq_answer(s.prereq_step, val or raw, loc, ans)
                if err:
                    reply = ChatMessageORM(
                        session_id=s.id,
                        role="assistant",
                        content=err,
                        meta_json=None,
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(reply)
                    out_new.append(reply)
                    val = None
            if val is not None:
                qkey = bio_qs[s.prereq_step]["key"]
                ans[qkey] = val
                apply_auto_skips(ans, qkey)
                s.answers = ans
                sync_session_to_email_user(db, s)
                next_step = next_biodata_step_after(s.prereq_step, ans)
                if next_step is None:
                    s.completed = True
                    s.prereq_step = len(bio_qs)
                    eu = sync_session_to_email_user(db, s)
                    if eu and eu.save_data_opt_in:
                        await rag_ingest_email_user(eu)
                    if s.save_data_opt_in and s.user_id:
                        await sync_chat_session_to_profile(db, s)
                    cards = await run_chat_matches(
                        db,
                        ans,
                        viewer_verified=_session_email_verified(db, s),
                        locale=loc,
                    )
                    summary = flow(loc, "matches_summary")
                    am = ChatMessageORM(
                        session_id=s.id,
                        role="assistant",
                        content=summary,
                        meta_json={"type": "matches", "cards": cards},
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(am)
                    out_new.append(am)
                else:
                    s.prereq_step = next_step
                    qtext = biodata_question_prompt_with_current(next_step, ans, loc)
                    am = ChatMessageORM(
                        session_id=s.id,
                        role="assistant",
                        content=qtext,
                        meta_json=None,
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(am)
                    out_new.append(am)

    s.updated_at = datetime.now(timezone.utc)
    db.add(s)
    db.commit()
    for m in out_new:
        db.refresh(m)
    return {"messages": [msg_to_dict(m) for m in out_new]}


@app.post("/chat/connection-requests")
def chat_create_connection_request(
    body: ConnectionCreateBody,
    db: Session = Depends(get_db),
    chat_token: str = Depends(chat_token_header),
):
    from app.email_users import RAG_EMAIL_USER_OFFSET
    from app.match_display import resolve_match_subject

    s = get_session_for_token(db, chat_token)
    if not s.completed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Finish the questionnaire to see matches first.")

    profile, email_user = resolve_match_subject(db, body.target_user_id)
    if not profile and not email_user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")

    if s.email_user_id and body.target_user_id >= RAG_EMAIL_USER_OFFSET:
        if body.target_user_id - RAG_EMAIL_USER_OFFSET == s.email_user_id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot send a request to yourself.")
    if s.user_id and body.target_user_id == s.user_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot send a request to yourself.")

    now = datetime.now(timezone.utc)
    req = ConnectionRequestORM(
        session_id=s.id,
        target_user_id=body.target_user_id,
        note=(body.note or "").strip() or None,
        status="pending",
        created_at=now,
        updated_at=now,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"id": req.id, "status": req.status, "target_user_id": req.target_user_id}


@app.get("/admin/chat/connection-requests")
def admin_list_connection_requests(
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
    status_filter: str | None = Query(None, alias="status"),
):
    q = db.query(ConnectionRequestORM)
    if status_filter:
        q = q.filter(ConnectionRequestORM.status == status_filter)
    rows = q.order_by(ConnectionRequestORM.id.desc()).limit(200).all()
    out: list[dict[str, Any]] = []
    for r in rows:
        sess = db.get(ChatSessionORM, r.session_id)
        out.append(
            {
                "id": r.id,
                "session_id": r.session_id,
                "session_user_id": sess.user_id if sess else None,
                "session_answers": sess.answers if sess else {},
                "target_user_id": r.target_user_id,
                "note": r.note,
                "status": r.status,
                "admin_note": r.admin_note,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )
    return out


@app.patch("/admin/chat/connection-requests/{request_id}")
def admin_patch_connection_request(
    request_id: int,
    body: AdminConnectionPatch,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    r = db.get(ConnectionRequestORM, request_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    st = body.status.strip().lower()
    if st not in ("pending", "accepted", "rejected"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "status must be pending, accepted, or rejected")
    r.status = st
    r.admin_note = body.admin_note
    r.updated_at = datetime.now(timezone.utc)
    db.add(r)
    db.commit()
    db.refresh(r)
    return {"id": r.id, "status": r.status, "admin_note": r.admin_note}


def session_to_admin_summary(sess: ChatSessionORM) -> dict[str, Any]:
    from app.question_engine import biodata_progress_counts

    ans = sess.answers or {}
    biodata_answered, biodata_total = biodata_progress_counts(ans)
    basic_answered = sum(
        1
        for q in BASIC_INTRO_QUESTIONS
        if ans.get(q["key"]) is not None and str(ans.get(q["key"])).strip()
    )
    return {
        "session_id": sess.id,
        "user_id": sess.user_id,
        "email_user_id": sess.email_user_id,
        "contact_email": sess.contact_email,
        "save_data_opt_in": sess.save_data_opt_in,
        "completed": sess.completed,
        "answered_count": basic_answered + biodata_answered,
        "question_total": len(BASIC_INTRO_QUESTIONS) + biodata_total,
        "intro_name": ans.get("intro_name"),
        "created_at": sess.created_at.isoformat() if sess.created_at else None,
        "updated_at": sess.updated_at.isoformat() if sess.updated_at else None,
    }


@app.get("/admin/chat/sessions")
def admin_list_chat_sessions(
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
    q: str | None = Query(None, description="Search contact email or intro name"),
    completed: bool | None = Query(None),
    user_id: int | None = Query(None),
    limit: int = Query(100, ge=1, le=300),
):
    query = db.query(ChatSessionORM)
    if user_id is not None:
        query = query.filter(ChatSessionORM.user_id == user_id)
    if completed is not None:
        query = query.filter(ChatSessionORM.completed == completed)
    rows = query.order_by(ChatSessionORM.id.desc()).limit(limit * 3 if q else limit).all()
    if q:
        needle = q.strip().lower()
        rows = [
            s
            for s in rows
            if needle in (s.contact_email or "").lower()
            or needle in str((s.answers or {}).get("intro_name", "")).lower()
            or needle in str(s.id)
        ][:limit]
    return [session_to_admin_summary(s) for s in rows]


@app.get("/admin/email-users")
def admin_list_email_users(
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
    q: str | None = Query(None),
    verified: bool | None = Query(None),
    limit: int = Query(200, ge=1, le=500),
):
    query = db.query(EmailUserORM)
    if verified is not None:
        query = query.filter(EmailUserORM.is_verified == verified)
    rows = query.order_by(EmailUserORM.id.desc()).limit(limit * 2 if q else limit).all()
    if q:
        needle = q.strip().lower()
        rows = [r for r in rows if needle in r.email or str(r.id) in needle][:limit]
    return [email_user_to_admin_dict(r, db) for r in rows]


@app.get("/admin/email-users/{email_user_id}")
def admin_get_email_user(
    email_user_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    eu = db.get(EmailUserORM, email_user_id)
    if not eu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Email user not found")
    data = email_user_to_admin_dict(eu, db)
    data["answers_display"] = answers_for_display(eu.answers, include_empty=True)
    return data


@app.patch("/admin/email-users/{email_user_id}/verify")
async def admin_verify_email_user(
    email_user_id: int,
    body: EmailVerifyBody,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    eu = db.get(EmailUserORM, email_user_id)
    if not eu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Email user not found")
    eu.is_verified = body.verified
    eu.updated_at = datetime.now(timezone.utc)
    db.add(eu)
    db.commit()
    db.refresh(eu)
    return email_user_to_admin_dict(eu, db)


@app.patch("/admin/email-users/{email_user_id}")
async def admin_patch_email_user(
    email_user_id: int,
    body: AdminEmailUserPatch,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    eu = db.get(EmailUserORM, email_user_id)
    if not eu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Email user not found")
    if body.is_verified is not None:
        eu.is_verified = body.is_verified
    if body.save_data_opt_in is not None:
        eu.save_data_opt_in = body.save_data_opt_in
    for field in ("gender", "religion", "district", "education", "occupation", "age_or_dob"):
        val = getattr(body, field)
        if val is not None:
            setattr(eu, field, val.strip() if isinstance(val, str) else val)
    if body.answers is not None:
        eu.answers = {**(eu.answers or {}), **body.answers}
        if body.bio_raw_text is None:
            eu.bio_raw_text = build_bio_text_from_chat(eu.answers, contact_email=eu.email)
        mapped = map_chat_answers_to_profile_fields(eu.answers)
        for field, val in mapped.items():
            if getattr(body, field) is None:
                setattr(eu, field, val)
    if body.bio_raw_text is not None:
        eu.bio_raw_text = body.bio_raw_text
    eu.updated_at = datetime.now(timezone.utc)
    db.add(eu)
    db.commit()
    db.refresh(eu)
    if body.reindex_rag and eu.save_data_opt_in:
        await rag_ingest_email_user(eu)
    data = email_user_to_admin_dict(eu, db)
    data["answers_display"] = answers_for_display(eu.answers, include_empty=True)
    return data


@app.delete("/admin/email-users/{email_user_id}")
async def admin_delete_email_user(
    email_user_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    eu = db.get(EmailUserORM, email_user_id)
    if not eu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Email user not found")
    sessions = db.query(ChatSessionORM).filter(ChatSessionORM.email_user_id == email_user_id).all()
    for s in sessions:
        db.delete(s)
    db.delete(eu)
    db.commit()
    await rag_delete(rag_user_id_for_email_user(email_user_id))
    if eu.auth_user_id:
        await rag_delete(eu.auth_user_id)
    return {"deleted": True, "email_user_id": email_user_id}


@app.delete("/admin/users/{target_id}")
async def admin_delete_user_data(
    target_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    purge_user_profile_data(db, target_id)
    await rag_delete(target_id)
    return {"deleted": True, "user_id": target_id}


@app.patch("/admin/users/{target_id}/record")
async def admin_patch_user_profile_record(
    target_id: int,
    body: AdminProfilePatch,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    p = get_or_create_profile(db, target_id)
    for field in ("gender", "religion", "district", "education", "occupation", "age_or_dob"):
        val = getattr(body, field)
        if val is not None:
            setattr(p, field, val.strip() if isinstance(val, str) else val)
    if body.chat_biodata is not None:
        extra = dict(p.extra_json or {})
        extra["chat_biodata"] = body.chat_biodata
        p.extra_json = extra
        if body.bio_raw_text is None:
            p.bio_raw_text = build_bio_text_from_chat(body.chat_biodata, contact_email=extra.get("contact_email"))
        mapped = map_chat_answers_to_profile_fields(body.chat_biodata)
        for field, val in mapped.items():
            if getattr(body, field) is None:
                setattr(p, field, val)
    if body.bio_raw_text is not None:
        p.bio_raw_text = body.bio_raw_text
    p.updated_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()
    db.refresh(p)
    if body.reindex_rag and p.bio_raw_text and p.bio_raw_text.strip():
        await rag_ingest(target_id, p.bio_raw_text, p.gender)
    disk = resolve_biodata_disk_path(p, target_id)
    has_file = disk is not None and disk.is_file()
    kind = "none"
    if has_file:
        kind = "pdf" if disk.suffix.lower() == ".pdf" else "txt"
    return {
        "user_id": p.user_id,
        "has_profile": True,
        "gender": p.gender,
        "religion": p.religion,
        "district": p.district,
        "education": p.education,
        "occupation": p.occupation,
        "age_or_dob": p.age_or_dob,
        "extra": p.extra_json or {},
        "biodata_filename": p.biodata_filename,
        "biodata_stored_name": p.biodata_stored_name,
        "biodata_mime": p.biodata_mime,
        "bio_raw_text": p.bio_raw_text or "",
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        "has_biodata_file": has_file,
        "biodata_kind": kind,
    }


@app.patch("/admin/chat/sessions/{session_id}")
async def admin_patch_chat_session(
    session_id: int,
    body: AdminChatSessionPatch,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    sess = db.get(ChatSessionORM, session_id)
    if not sess:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    if body.contact_email is not None:
        email, err = validate_email(body.contact_email)
        if err:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, err)
        eu = get_or_create_email_user(db, email, auth_user_id=sess.user_id)
        sess.contact_email = eu.email
        sess.email_user_id = eu.id
    if body.user_id is not None:
        sess.user_id = body.user_id
    if body.answers is not None:
        sess.answers = {**(sess.answers or {}), **body.answers}
    if body.completed is not None:
        sess.completed = body.completed
    sess.updated_at = datetime.now(timezone.utc)
    db.add(sess)
    db.commit()
    db.refresh(sess)
    synced_user_id: int | None = None
    if body.sync_to_profile:
        synced_user_id = await sync_chat_session_to_profile(db, sess, body.user_id)
    summary = session_to_admin_summary(sess)
    summary["synced_user_id"] = synced_user_id
    return summary


@app.post("/admin/chat/sessions/{session_id}/sync-profile")
async def admin_sync_chat_session_to_profile(
    session_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
    target_user_id: int | None = Query(None),
):
    sess = db.get(ChatSessionORM, session_id)
    if not sess:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    uid = await sync_chat_session_to_profile(db, sess, target_user_id)
    return {"synced_user_id": uid, "session_id": session_id}


@app.delete("/admin/chat/sessions/{session_id}")
def admin_delete_chat_session(
    session_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    sess = db.get(ChatSessionORM, session_id)
    if not sess:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    db.delete(sess)
    db.commit()
    return {"deleted": True, "session_id": session_id}


@app.get("/admin/chat/sessions/{session_id}/messages")
def admin_get_chat_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    _admin_id: int = Depends(decode_admin_id),
):
    msgs = (
        db.query(ChatMessageORM)
        .filter(ChatMessageORM.session_id == session_id)
        .order_by(ChatMessageORM.id.asc())
        .all()
    )
    sess = db.get(ChatSessionORM, session_id)
    ans = sess.answers if sess else {}
    profile_chat: dict[str, Any] | None = None
    if sess and sess.user_id:
        prof = db.get(MatrimonialProfileORM, sess.user_id)
        if prof and prof.extra_json:
            profile_chat = prof.extra_json.get("chat_biodata")
    elif sess and sess.email_user_id:
        eu = db.get(EmailUserORM, sess.email_user_id)
        if eu and eu.answers:
            profile_chat = eu.answers
    loc = session_locale(sess) if sess else "en"
    return {
        "session_id": session_id,
        "user_id": sess.user_id if sess else None,
        "email_user_id": sess.email_user_id if sess else None,
        "contact_email": sess.contact_email if sess else None,
        "save_data_opt_in": sess.save_data_opt_in if sess else None,
        "completed": sess.completed if sess else None,
        "answers": ans,
        "answers_display": localized_answers_for_display(ans, locale=loc, include_empty=True),
        "question_total": chat_question_total(ans, loc),
        "profile_chat_biodata": profile_chat,
        "messages": [msg_to_dict(m) for m in msgs],
    }
