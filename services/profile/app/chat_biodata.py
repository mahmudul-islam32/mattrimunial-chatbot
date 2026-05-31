"""Build structured biodata text and profile fields from chat session answers."""

from __future__ import annotations

from typing import Any

from app.biodata_questions import infer_gender_from_answers
from app.question_catalog import (
    all_chat_questions,
    get_all_biodata_questions,
    get_basic_intro_questions,
)

BASIC_INTRO_QUESTIONS = get_basic_intro_questions("en")
ALL_CHAT_QUESTIONS: list[dict[str, str]] = all_chat_questions("en")


def answers_for_display(answers: dict[str, Any] | None, *, include_empty: bool = False) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for q in ALL_CHAT_QUESTIONS:
        v = (answers or {}).get(q["key"])
        text = str(v).strip() if v is not None else ""
        if text or include_empty:
            out.append(
                {
                    "key": q["key"],
                    "section": q["section"],
                    "question": q["prompt"],
                    "answer": text,
                }
            )
    return out


def build_bio_text_from_chat(
    answers: dict[str, Any] | None,
    *,
    contact_email: str | None = None,
) -> str:
    lines: list[str] = []
    if contact_email:
        lines.append(f"Email: {contact_email.strip()}")
    seen: set[str] = set()
    for q in ALL_CHAT_QUESTIONS:
        v = (answers or {}).get(q["key"])
        if v is not None and str(v).strip():
            lines.append(f"{q['prompt']}: {str(v).strip()}")
            seen.add(q["key"])
    for q in get_all_biodata_questions("en"):
        if q["key"] in seen:
            continue
        v = (answers or {}).get(q["key"])
        if v is not None and str(v).strip():
            lines.append(f"{q['prompt']}: {str(v).strip()}")
    return "\n".join(lines)


def map_chat_answers_to_profile_fields(answers: dict[str, Any] | None) -> dict[str, str]:
    ans = answers or {}
    out: dict[str, str] = {}
    gender = infer_gender_from_answers(ans)
    if gender:
        out["gender"] = gender
    loc = ans.get("intro_location")
    if loc and str(loc).strip():
        out["district"] = str(loc).strip()
    elif ans.get("present_address"):
        out["district"] = str(ans["present_address"]).strip()[:120]
    occ = ans.get("occupation")
    if occ and str(occ).strip():
        out["occupation"] = str(occ).strip()
    edu = (
        ans.get("education_summary")
        or ans.get("graduation_subject")
        or ans.get("institution_name")
        or ans.get("hsc_group")
    )
    if edu and str(edu).strip():
        out["education"] = str(edu).strip()
    age = ans.get("intro_age_range") or ans.get("birth_year")
    if age and str(age).strip():
        out["age_or_dob"] = str(age).strip()
    fiqh = ans.get("fiqh")
    religion = ans.get("religion") or fiqh
    if religion and str(religion).strip():
        out["religion"] = str(religion).strip()
    return out
