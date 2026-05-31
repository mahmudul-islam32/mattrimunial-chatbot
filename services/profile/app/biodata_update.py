"""Smart selective biodata updates in chat (no full re-questionnaire)."""

from __future__ import annotations

import re
from typing import Any

from app.localized import basic_intro_questions, biodata_questions, flow
from app.question_catalog import all_chat_questions, get_question_item
from app.question_engine import apply_auto_skips, normalize_biodata_answer

# Aliases per field key (lowercase). Longer phrases should be checked first via scoring.
FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "intro_name": ("name", "your name", "call me", "নাম", "নামে"),
    "intro_age_range": ("age", "age range", "how old", "বয়স"),
    "intro_location": (
        "location",
        "city",
        "district",
        "where live",
        "living in",
        "অবস্থান",
        "জেলা",
        "শহর",
        "থাকি",
        "থাকেন",
    ),
    "intro_about": (
        "about me",
        "about yourself",
        "tell about",
        "introduction",
        "bio",
        "নিজের সম্পর্কে",
        "নিজের",
        "পরিচয়",
        "সম্পর্কে",
    ),
    "biodata_type": ("biodata type", "gender", "male", "female", "পুরুষ", "মহিলা", "বায়োডাটার ধরন"),
    "marital_status": ("marital", "married", "single", "divorced", "বৈবাহিক", "বিবাহিত", "অবিবাহিত"),
    "height": ("height", "tall", "উচ্চতা"),
    "education_summary": ("education", "qualification", "degree", "study", "শিক্ষা", "পড়াশোনা"),
    "occupation": ("occupation", "job", "profession", "work", "পেশা", "চাকরি"),
    "father_alive": ("father alive", "father living", "পিতা জীবিত", "বাবা জীবিত"),
    "father_profession": ("father profession", "father job", "পিতার পেশা", "বাবার পেশা"),
    "mother_alive": ("mother alive", "mother living", "মাতা জীবিত", "মায়ের"),
    "mother_profession": ("mother profession", "mother job", "মাতার পেশা"),
    "brothers_count": ("brothers", "how many brothers", "ভাই", "ভাইয়ের সংখ্যা"),
    "brothers_info": ("brothers info", "brother details", "ভাইদের"),
    "sisters_count": ("sisters", "how many sisters", "বোন", "বোনের সংখ্যা"),
    "sisters_info": ("sisters info", "sister details", "বোনদের"),
    "family_financial_status": (
        "family financial",
        "family money",
        "family status",
        "আর্থিক",
        "পারিবারিক আর্থিক",
    ),
    "religion": ("religion", "faith", "islam", "ধর্ম", "মাজহাব"),
    "partner_preferences": (
        "partner",
        "spouse",
        "wife",
        "husband",
        "life partner",
        "preference",
        "পছন্দের জীবনসঙ্গী",
        "সঙ্গী",
        "জীবনসঙ্গী",
    ),
    "guardians_agree": ("guardian", "guardians", "parents agree", "অভিভাবক", "সম্মত"),
    "testify_truth": ("truth", "pledge", "testify", "সত্য", "অঙ্গীকার"),
}

SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "basic": ("basic", "intro", "মৌলিক"),
    "personal": ("personal details", "personal", "ব্যক্তিগত বিবরণ"),
    "education": ("education section", "শিক্ষা"),
    "family": ("family", "পারিবারিক", "পরিবার"),
    "religion_section": ("religion section", "ধর্মীয়"),
    "partner": ("partner section", "expected partner", "পছন্দের"),
}

SECTION_FIELDS: dict[str, tuple[str, ...]] = {
    "basic": ("intro_name", "intro_age_range", "intro_location", "intro_about"),
    "personal": ("biodata_type", "marital_status", "height"),
    "education": ("education_summary", "occupation"),
    "family": (
        "father_alive",
        "father_profession",
        "mother_alive",
        "mother_profession",
        "brothers_count",
        "brothers_info",
        "sisters_count",
        "sisters_info",
        "family_financial_status",
    ),
    "religion_section": ("religion",),
    "partner": ("partner_preferences", "guardians_agree"),
}


def updatable_field_keys(locale: str = "en") -> list[str]:
    return [q["key"] for q in all_chat_questions(locale)]


def _field_label(key: str, locale: str) -> str:
    item = get_question_item(key)
    if item:
        label = item["prompt_bn" if locale == "bn" else "prompt_en"]
        return label.rstrip("?").strip()
    for q in all_chat_questions(locale):
        if q["key"] == key:
            return q["prompt"].rstrip("?").strip()
    return key.replace("_", " ").title()


def update_field_menu(locale: str) -> str:
    return flow(locale, "update_field_menu")


def update_what_prompt(locale: str) -> str:
    return flow(locale, "update_what_prompt") + "\n\n" + update_field_menu(locale)


def update_value_prompt(key: str, answers: dict[str, Any], locale: str) -> str:
    label = _field_label(key, locale)
    cur = answers.get(key)
    base = flow(locale, "update_value_prompt", label=label)
    if cur is not None and str(cur).strip():
        return base + flow(locale, "current_skip", current=str(cur).strip())
    return base


def _score_alias(text: str, alias: str) -> int:
    if alias not in text:
        return 0
    return len(alias) + (10 if re.search(rf"\b{re.escape(alias)}\b", text) else 0)


def resolve_update_fields(user_text: str, locale: str = "en") -> list[str]:
    """Map free-text request to one or more biodata field keys."""
    text = user_text.strip().lower()
    if not text:
        return []

    allowed = set(updatable_field_keys(locale))
    scores: dict[str, int] = {}

    for section_key, phrases in SECTION_ALIASES.items():
        if any(p in text for p in phrases):
            for fk in SECTION_FIELDS.get(section_key, ()):
                if fk in allowed:
                    scores[fk] = scores.get(fk, 0) + 50

    for key, aliases in FIELD_ALIASES.items():
        if key not in allowed:
            continue
        for alias in aliases:
            s = _score_alias(text, alias.lower())
            if s:
                scores[key] = max(scores.get(key, 0), s)

    if not scores:
        # Fallback: match substrings of field labels
        for q in all_chat_questions(locale):
            key = q["key"]
            label = q["prompt"].lower()
            words = [w for w in re.split(r"[\s,—–-]+", label) if len(w) >= 4]
            hits = sum(1 for w in words if w in text)
            if hits >= 2 or (len(words) == 1 and words[0] in text):
                scores[key] = scores.get(key, 0) + 20 + hits

    if not scores:
        return []

    ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))
    top_score = ranked[0][1]
    # Include all fields within 80% of top score when user likely named multiple items
    threshold = max(top_score * 0.8, top_score - 5)
    return [k for k, sc in ranked if sc >= threshold]


def validate_answer_for_key(
    key: str,
    raw: str,
    *,
    locale: str = "en",
    answers: dict[str, Any] | None = None,
) -> tuple[str | None, str | None]:
    text = raw.strip()
    if not text:
        return None, flow(locale, "answer_required")

    basic_keys = {q["key"] for q in basic_intro_questions(locale)}
    if key in basic_keys:
        return text, None

    return normalize_biodata_answer(key, text, locale=locale, answers=answers)


def apply_field_updates(
    answers: dict[str, Any],
    key: str,
    value: str,
) -> None:
    answers[key] = value
    apply_auto_skips(answers, key)


def format_applied_summary(
    updates: list[tuple[str, str]],
    locale: str,
) -> str:
    lines = [flow(locale, "update_applied_header")]
    for key, val in updates:
        lines.append(flow(locale, "update_applied_line", label=_field_label(key, locale), value=val))
    lines.append(flow(locale, "update_applied_footer"))
    return "\n".join(lines)
