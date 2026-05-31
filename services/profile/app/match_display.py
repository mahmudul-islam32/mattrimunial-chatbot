"""Public vs personal fields for match cards."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

from app.biodata_questions import infer_gender_from_answers
from app.email_users import RAG_EMAIL_USER_OFFSET
from app.question_catalog import get_question_item

# Never show in public match cards.
PERSONAL_ANSWER_KEYS = frozenset(
    {
        "intro_name",
        "intro_location",
        "permanent_address",
        "present_address",
        "grew_up_where",
        "brothers_info",
        "sisters_info",
    }
)

# Safe to show before admin verification.
PUBLIC_ANSWER_KEYS = frozenset(
    {
        "biodata_type",
        "marital_status",
        "intro_age_range",
        "birth_year",
        "height",
        "intro_about",
        "education_summary",
        "occupation",
        "monthly_income",
        "father_alive",
        "father_profession",
        "mother_alive",
        "mother_profession",
        "brothers_count",
        "sisters_count",
        "family_financial_status",
        "family_religious_condition",
        "religion",
        "partner_preferences",
        "guardians_agree",
    }
)

PUBLIC_LABELS_EN: dict[str, str] = {
    "biodata_type": "Biodata type",
    "marital_status": "Marital status",
    "intro_age_range": "Age",
    "birth_year": "Birth year",
    "height": "Height",
    "intro_about": "About you",
    "education_summary": "Education",
    "occupation": "Occupation",
    "monthly_income": "Monthly income",
    "father_alive": "Father alive",
    "father_profession": "Father's profession",
    "mother_alive": "Mother alive",
    "mother_profession": "Mother's profession",
    "brothers_count": "Brothers",
    "sisters_count": "Sisters",
    "family_financial_status": "Family financial status",
    "family_religious_condition": "Family religious condition",
    "religion": "Religion",
    "partner_preferences": "Partner preferences",
    "guardians_agree": "Guardians agree",
    "intro_name": "Name",
    "intro_location": "Location",
    "permanent_address": "Permanent address",
    "present_address": "Present address",
    "grew_up_where": "Grew up",
    "brothers_info": "Brothers' details",
    "sisters_info": "Sisters' details",
}

PUBLIC_LABELS_BN: dict[str, str] = {
    "biodata_type": "বায়োডাটার ধরন",
    "marital_status": "বৈবাহিক অবস্থা",
    "intro_age_range": "বয়স",
    "birth_year": "জন্ম সাল",
    "height": "উচ্চতা",
    "intro_about": "নিজের সম্পর্কে",
    "education_summary": "শিক্ষা",
    "occupation": "পেশা",
    "monthly_income": "মাসিক আয়",
    "father_alive": "পিতা জীবিত",
    "father_profession": "পিতার পেশা",
    "mother_alive": "মাতা জীবিত",
    "mother_profession": "মাতার পেশা",
    "brothers_count": "ভাই",
    "sisters_count": "বোন",
    "family_financial_status": "পারিবারিক আর্থিক অবস্থা",
    "family_religious_condition": "পারিবারিক ধর্মীয় অবস্থা",
    "religion": "ধর্ম",
    "partner_preferences": "পছন্দের জীবনসঙ্গী",
    "guardians_agree": "অভিভাবকের সম্মতি",
    "intro_name": "নাম",
    "intro_location": "অবস্থান",
    "permanent_address": "স্থায়ী ঠিকানা",
    "present_address": "বর্তমান ঠিকানা",
    "grew_up_where": "বেড়ে ওঠার স্থান",
    "brothers_info": "ভাইদের বিবরণ",
    "sisters_info": "বোনদের বিবরণ",
}


def _label(key: str, locale: str) -> str:
    table = PUBLIC_LABELS_BN if locale == "bn" else PUBLIC_LABELS_EN
    item = get_question_item(key)
    if item:
        return item["prompt_bn" if locale == "bn" else "prompt_en"].rstrip("?")
    return table.get(key, key.replace("_", " ").title())


def _field_rows(answers: dict[str, Any], keys: frozenset[str], locale: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for key in keys:
        val = answers.get(key)
        if val is None or not str(val).strip():
            continue
        rows.append({"key": key, "label": _label(key, locale), "value": str(val).strip()})
    return rows


def public_highlights(answers: dict[str, Any] | None, *, locale: str = "en") -> list[dict[str, str]]:
    return _field_rows(answers or {}, PUBLIC_ANSWER_KEYS, locale)


def personal_highlights(answers: dict[str, Any] | None, *, locale: str = "en") -> list[dict[str, str]]:
    return _field_rows(answers or {}, PERSONAL_ANSWER_KEYS, locale)


def resolve_match_subject(db: "Session", user_id: int) -> tuple[Any | None, Any | None]:
    """Return (MatrimonialProfileORM|None, EmailUserORM|None)."""
    from app.main import EmailUserORM, MatrimonialProfileORM

    if user_id >= RAG_EMAIL_USER_OFFSET:
        eu = db.get(EmailUserORM, user_id - RAG_EMAIL_USER_OFFSET)
        return None, eu

    profile = db.get(MatrimonialProfileORM, user_id)
    if profile:
        return profile, None

    eu = db.query(EmailUserORM).filter(EmailUserORM.auth_user_id == user_id).first()
    return None, eu


def _answers_for_subject(profile: Any | None, email_user: Any | None) -> dict[str, Any]:
    if email_user and email_user.answers:
        return dict(email_user.answers)
    if profile and profile.extra_json:
        chat = profile.extra_json.get("chat_biodata")
        if isinstance(chat, dict) and chat:
            return dict(chat)
    return {}


def _avatar_url(profile: Any | None, email_user: Any | None) -> str | None:
    for src in (email_user, profile):
        if not src:
            continue
        extra = getattr(src, "extra_json", None) or {}
        if isinstance(extra, dict):
            url = extra.get("avatar_url")
            if url:
                return str(url).strip() or None
    return None


def _profile_scalar_fields(profile: Any | None, email_user: Any | None) -> dict[str, str | None]:
    src = email_user or profile
    if not src:
        return {
            "religion": None,
            "district": None,
            "education": None,
            "occupation": None,
            "age_or_dob": None,
            "gender": None,
        }
    answers = _answers_for_subject(profile, email_user)
    gender = infer_gender_from_answers(answers) or getattr(src, "gender", None)
    return {
        "religion": getattr(src, "religion", None) or answers.get("religion") or answers.get("fiqh"),
        "district": getattr(src, "district", None),
        "education": getattr(src, "education", None) or answers.get("education_summary"),
        "occupation": getattr(src, "occupation", None) or answers.get("occupation"),
        "age_or_dob": getattr(src, "age_or_dob", None) or answers.get("intro_age_range") or answers.get("birth_year"),
        "gender": gender,
    }


def build_match_card(
    db: "Session",
    user_id: int,
    rag_score: float,
    *,
    viewer_verified: bool = False,
    locale: str = "en",
) -> dict[str, Any]:
    profile, email_user = resolve_match_subject(db, user_id)
    if not profile and not email_user:
        return {
            "user_id": user_id,
            "rag_score": rag_score,
            "religion": None,
            "district": None,
            "education": None,
            "occupation": None,
            "avatar_url": None,
            "highlights": [],
            "personal": None,
            "viewer_verified": viewer_verified,
        }

    answers = _answers_for_subject(profile, email_user)
    scalars = _profile_scalar_fields(profile, email_user)
    display_answers = dict(answers)
    if not str(display_answers.get("religion") or "").strip() and display_answers.get("fiqh"):
        display_answers["religion"] = display_answers["fiqh"]
    highlights = public_highlights(display_answers, locale=locale)

    # Backfill headline fields from structured answers when profile columns are empty.
    if not scalars["education"]:
        scalars["education"] = answers.get("education_summary")
    if not scalars["occupation"]:
        scalars["occupation"] = answers.get("occupation")
    if not scalars["religion"]:
        scalars["religion"] = answers.get("religion") or answers.get("fiqh")

    personal: dict[str, Any] | None = None
    if viewer_verified:
        personal_rows = personal_highlights(answers, locale=locale)
        contact_email = email_user.email if email_user else None
        if not contact_email and profile and profile.extra_json:
            contact_email = profile.extra_json.get("contact_email")
        personal = {
            "highlights": personal_rows,
            "contact_email": contact_email,
        }

    return {
        "user_id": user_id,
        "rag_score": rag_score,
        "religion": scalars["religion"],
        "district": scalars["district"],
        "education": scalars["education"],
        "occupation": scalars["occupation"],
        "age_or_dob": scalars["age_or_dob"],
        "gender": scalars["gender"],
        "avatar_url": _avatar_url(profile, email_user),
        "highlights": highlights,
        "personal": personal,
        "viewer_verified": viewer_verified,
    }


def build_public_rag_text(answers: dict[str, Any] | None) -> str:
    """Text for RAG indexing — excludes name, email, and exact addresses."""
    lines: list[str] = []
    for row in public_highlights(answers or {}, locale="en"):
        lines.append(f"{row['label']}: {row['value']}")
    for row in personal_highlights(answers or {}, locale="en"):
        # Include personal fields for better retrieval, but never returned in snippets to clients.
        lines.append(f"{row['label']}: {row['value']}")
    return "\n".join(lines)
