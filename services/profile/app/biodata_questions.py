"""Biodata question access and gender helpers."""

from __future__ import annotations

from app.question_catalog import BIODATA_QUESTIONS, get_all_biodata_questions, get_chat_biodata_questions

__all__ = [
    "BIODATA_QUESTIONS",
    "get_all_biodata_questions",
    "get_chat_biodata_questions",
    "infer_gender_from_answers",
    "normalize_gender_literal",
    "question_prompt",
]


def question_prompt(step: int) -> str:
    """Format prompt with progress and section header when the section changes."""
    q = BIODATA_QUESTIONS[step]
    total = len(BIODATA_QUESTIONS)
    section_prefix = ""
    if step == 0 or BIODATA_QUESTIONS[step - 1]["section"] != q["section"]:
        section_prefix = f"{q['section']}\n\n"
    return f"{section_prefix}{q['prompt']}"


def infer_gender_from_answers(answers: dict) -> str | None:
    """Derive requester gender from biodata_type for matching."""
    raw = (answers.get("biodata_type") or "").strip().lower()
    if not raw:
        return None
    if any(x in raw for x in ("female", "woman", "women", "bride", "girl", "মহিলা", "নারী")):
        return "female"
    if any(x in raw for x in ("male", "man", "men", "groom", "boy", "পুরুষ")):
        return "male"
    return normalize_gender_literal(raw)


def normalize_gender_literal(text: str) -> str | None:
    t = text.lower().strip()
    if t in ("male", "m", "পুরুষ", "man", "groom"):
        return "male"
    if t in ("female", "f", "মহিলা", "woman", "bride"):
        return "female"
    return None
