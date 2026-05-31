"""Locale-aware question catalogs and chat flow strings."""

from __future__ import annotations

from typing import Any

from app.i18n_bn import FLOW_BN, FLOW_EN
from app.question_catalog import all_chat_questions, get_basic_intro_questions, get_chat_biodata_questions
from app.question_engine import (
    biodata_is_complete,
    biodata_progress_counts,
    is_question_applicable,
)

SUPPORTED_LOCALES = frozenset({"en", "bn"})


def resolve_locale(header: str | None) -> str:
    if not header:
        return "en"
    code = header.strip().lower()[:2]
    return "bn" if code == "bn" else "en"


def flow(locale: str, key: str, **kwargs: Any) -> str:
    table = FLOW_BN if locale == "bn" else FLOW_EN
    text = table.get(key, FLOW_EN.get(key, key))
    return text.format(**kwargs) if kwargs else text


def basic_intro_questions(locale: str) -> list[dict[str, str]]:
    return get_basic_intro_questions(locale)


def biodata_questions(locale: str) -> list[dict[str, str]]:
    return get_chat_biodata_questions(locale)


def basic_question_prompt(step: int, locale: str) -> str:
    qs = basic_intro_questions(locale)
    return qs[step]["prompt"]


def biodata_question_prompt(step: int, locale: str, answers: dict[str, Any] | None = None) -> str:
    qs = biodata_questions(locale)
    q = qs[step]
    section_prefix = ""
    if step == 0 or qs[step - 1]["section"] != q["section"]:
        section_prefix = f"{q['section']}\n\n"
    return flow(locale, "section_progress", section_prefix=section_prefix, prompt=q["prompt"])


def basic_question_prompt_with_current(step: int, answers: dict[str, Any], locale: str) -> str:
    qs = basic_intro_questions(locale)
    q = qs[step]
    cur = answers.get(q["key"])
    base = basic_question_prompt(step, locale)
    if cur and str(cur).strip():
        return base + flow(locale, "current_skip", current=cur)
    return base


def biodata_question_prompt_with_current(step: int, answers: dict[str, Any], locale: str) -> str:
    qs = biodata_questions(locale)
    q = qs[step]
    cur = answers.get(q["key"])
    base = biodata_question_prompt(step, locale, answers)
    if cur and str(cur).strip():
        return base + flow(locale, "current_skip", current=cur)
    return base


def first_chat_prompt(locale: str) -> str:
    return flow(locale, "first_chat")


def consent_prompt(locale: str) -> str:
    return flow(locale, "consent")


def welcome_back_message(email: str, is_verified: bool, locale: str) -> str:
    verified = flow(locale, "verified_suffix") if is_verified else ""
    return flow(locale, "welcome_back", email=email, verified=verified)


def thanks_email_message(email: str, locale: str) -> str:
    return flow(locale, "thanks_email", email=email) + consent_prompt(locale)


def all_chat_questions_for_locale(locale: str) -> list[dict[str, str]]:
    return all_chat_questions(locale)


def answers_for_display(
    answers: dict[str, Any] | None,
    *,
    locale: str = "en",
    include_empty: bool = False,
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    ans = answers or {}
    biodata_keys = {q["key"] for q in biodata_questions(locale)}
    for q in all_chat_questions_for_locale(locale):
        if q["key"] in biodata_keys and not is_question_applicable(q["key"], ans):
            continue
        v = ans.get(q["key"])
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


def chat_question_total(answers: dict[str, Any] | None, locale: str) -> int:
    _, biodata_total = biodata_progress_counts(answers)
    return len(basic_intro_questions(locale)) + biodata_total


def apply_locale_to_session(session: Any, requested: str | None) -> tuple[str, bool]:
    """Persist requested locale on session. Returns (effective locale, changed)."""
    loc = resolve_locale(requested) if requested else (getattr(session, "locale", None) or "en")
    previous = getattr(session, "locale", None) or "en"
    changed = loc != previous
    if changed:
        session.locale = loc
    return loc, changed


def pending_question_prompt_for_session(session: Any) -> str | None:
    """Current questionnaire prompt for this session state, in session locale."""
    loc = getattr(session, "locale", None) or "en"
    ans = session.answers or {}
    basic_qs = basic_intro_questions(loc)
    if getattr(session, "biodata_update_pending", False):
        from app.biodata_update import update_value_prompt, update_what_prompt

        keys = getattr(session, "biodata_update_keys", None) or []
        idx = int(getattr(session, "biodata_update_index", 0) or 0)
        if keys and idx < len(keys):
            return update_value_prompt(keys[idx], ans, loc)
        return update_what_prompt(loc)
    if getattr(session, "return_choice_pending", False):
        return flow(loc, "return_choice")
    if session.completed:
        return None
    if not session.contact_email:
        return first_chat_prompt(loc)
    if session.save_data_opt_in is None:
        return consent_prompt(loc)
    if session.basic_step < len(basic_qs):
        return basic_question_prompt_with_current(session.basic_step, ans, loc)
    if not biodata_is_complete(ans):
        return biodata_question_prompt_with_current(session.prereq_step, ans, loc)
    return flow(loc, "return_choice")
