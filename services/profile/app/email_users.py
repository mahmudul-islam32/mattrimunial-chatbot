"""Email-based users: one identity per email, with or without registration."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from app.biodata_questions import BIODATA_QUESTIONS
from app.chat_biodata import BASIC_INTRO_QUESTIONS, build_bio_text_from_chat, map_chat_answers_to_profile_fields

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from app.main import ChatSessionORM, EmailUserORM

# Keep RAG user ids disjoint from auth user ids (typically small integers).
RAG_EMAIL_USER_OFFSET = 500_000_000


def rag_user_id_for_email_user(email_user_id: int) -> int:
    return RAG_EMAIL_USER_OFFSET + email_user_id


def get_or_create_email_user(db: Session, email: str, auth_user_id: int | None = None) -> EmailUserORM:
    from app.main import EmailUserORM

    normalized = email.strip().lower()
    row = db.query(EmailUserORM).filter(EmailUserORM.email == normalized).first()
    now = datetime.now(timezone.utc)
    if row:
        if auth_user_id and not row.auth_user_id:
            row.auth_user_id = auth_user_id
            row.updated_at = now
            db.add(row)
            db.commit()
            db.refresh(row)
        return row
    row = EmailUserORM(
        email=normalized,
        auth_user_id=auth_user_id,
        is_verified=False,
        save_data_opt_in=None,
        answers={},
        bio_raw_text=None,
        extra_json={},
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def email_user_has_biodata(answers: dict[str, Any] | None) -> bool:
    if not answers:
        return False
    return any(v is not None and str(v).strip() for v in answers.values())


def compute_resume_steps(session: ChatSessionORM) -> None:
    from app.question_engine import compute_biodata_resume_step

    ans = session.answers or {}
    basic = 0
    for q in BASIC_INTRO_QUESTIONS:
        val = ans.get(q["key"])
        if val is not None and str(val).strip():
            basic += 1
        else:
            break
    session.basic_step = basic
    if basic >= len(BASIC_INTRO_QUESTIONS):
        session.prereq_step = compute_biodata_resume_step(ans)
    else:
        session.prereq_step = 0


def basic_question_prompt_with_current(step: int, answers: dict[str, Any], locale: str = "en") -> str:
    from app.localized import basic_question_prompt_with_current as _fn

    return _fn(step, answers, locale)


def biodata_question_prompt_with_current(step: int, answers: dict[str, Any], locale: str = "en") -> str:
    from app.localized import biodata_question_prompt_with_current as _fn

    return _fn(step, answers, locale)


def apply_answer_skip(raw: str, current: Any, locale: str = "en") -> tuple[str | None, str | None]:
    from app.localized import flow

    if raw.strip().lower() in ("skip", "keep", "same", "next"):
        if current is not None and str(current).strip():
            return str(current).strip(), None
        return None, flow(locale, "skip_no_value")
    return raw.strip(), None


def sync_session_to_email_user(db: Session, session: ChatSessionORM) -> EmailUserORM | None:
    from app.main import EmailUserORM

    if not session.email_user_id:
        return None
    eu = db.get(EmailUserORM, session.email_user_id)
    if not eu:
        return None
    eu.answers = dict(session.answers or {})
    if session.save_data_opt_in is not None:
        eu.save_data_opt_in = session.save_data_opt_in
    mapped = map_chat_answers_to_profile_fields(eu.answers)
    for field, val in mapped.items():
        setattr(eu, field, val)
    bio = build_bio_text_from_chat(eu.answers, contact_email=eu.email)
    if bio.strip():
        eu.bio_raw_text = bio
    eu.updated_at = datetime.now(timezone.utc)
    db.add(eu)
    db.commit()
    db.refresh(eu)
    return eu


def backfill_email_users_from_sessions(db: Session) -> int:
    """Link legacy chat sessions (contact_email only) to email_users rows."""
    from app.main import ChatSessionORM

    updated = 0
    sessions = (
        db.query(ChatSessionORM)
        .filter(ChatSessionORM.contact_email.isnot(None), ChatSessionORM.contact_email != "")
        .all()
    )
    for s in sessions:
        email = (s.contact_email or "").strip().lower()
        if not email:
            continue
        eu = get_or_create_email_user(db, email, auth_user_id=s.user_id)
        if s.email_user_id != eu.id:
            s.email_user_id = eu.id
            updated += 1
        if s.answers and email_user_has_biodata(s.answers):
            eu.answers = dict(s.answers)
            if s.save_data_opt_in is not None:
                eu.save_data_opt_in = s.save_data_opt_in
            mapped = map_chat_answers_to_profile_fields(eu.answers)
            for field, val in mapped.items():
                setattr(eu, field, val)
            bio = build_bio_text_from_chat(eu.answers, contact_email=eu.email)
            if bio.strip():
                eu.bio_raw_text = bio
            eu.updated_at = datetime.now(timezone.utc)
            db.add(eu)
            updated += 1
        db.add(s)
    if updated:
        db.commit()
    return updated


def email_user_to_admin_dict(eu: EmailUserORM, db: Session) -> dict[str, Any]:
    from app.main import ChatSessionORM
    from app.question_engine import biodata_progress_counts

    session_count = db.query(ChatSessionORM).filter(ChatSessionORM.email_user_id == eu.id).count()
    ans = eu.answers or {}
    biodata_answered, biodata_total = biodata_progress_counts(ans)
    basic_answered = sum(
        1
        for q in BASIC_INTRO_QUESTIONS
        if ans.get(q["key"]) is not None and str(ans.get(q["key"])).strip()
    )
    answered = basic_answered + biodata_answered
    return {
        "id": eu.id,
        "email": eu.email,
        "is_verified": eu.is_verified,
        "auth_user_id": eu.auth_user_id,
        "save_data_opt_in": eu.save_data_opt_in,
        "session_count": session_count,
        "answered_count": answered,
        "question_total": len(BASIC_INTRO_QUESTIONS) + biodata_total,
        "gender": eu.gender,
        "religion": eu.religion,
        "district": eu.district,
        "education": eu.education,
        "occupation": eu.occupation,
        "age_or_dob": eu.age_or_dob,
        "bio_raw_text": eu.bio_raw_text or "",
        "answers": ans,
        "created_at": eu.created_at.isoformat() if eu.created_at else None,
        "updated_at": eu.updated_at.isoformat() if eu.updated_at else None,
    }
