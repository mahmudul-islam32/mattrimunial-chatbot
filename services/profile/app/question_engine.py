"""Rule engine: conditional biodata questions, answer parsing, and skip logic."""

from __future__ import annotations

import re
from typing import Any, Literal

from app.biodata_questions import infer_gender_from_answers, normalize_gender_literal
from app.question_catalog import BIODATA_QUESTIONS

QuestionType = Literal["text", "count", "yes_no", "yes_no_alive", "gender", "optional"]

# Keys that accept n/a, none, not applicable as a valid answer.
OPTIONAL_KEYS = frozenset(
    {
        "current_study_year",
        "graduation_subject",
        "institution_name",
        "profession_description",
        "monthly_income",
        "uncles_profession",
        "deen_work",
        "niqab_since",
        "mental_physical_diseases",
    }
)

COUNT_KEYS = frozenset({"brothers_count", "sisters_count"})

YES_NO_ALIVE_KEYS = frozenset({"father_alive", "mother_alive"})

YES_NO_KEYS = frozenset(
    {
        "guardians_agree",
        "job_after_marriage",
        "study_after_marriage",
        "parents_know_submission",
        "testify_truth",
        "agree_false_info_consequence",
        "mahram_compliance",
        "quran_recitation",
    }
)

GENDER_KEY = "biodata_type"

FEMALE_ONLY_KEYS = frozenset({"niqab_since"})

ZERO_TOKENS = frozenset(
    {
        "0",
        "zero",
        "none",
        "no",
        "n",
        "n/a",
        "na",
        "nil",
        "nothing",
        "nobody",
        "no one",
        "dont have",
        "don't have",
        "do not have",
        "not any",
        "kono na",
        "kono nai",
        "kichu na",
        "kichu nai",
        "nai",
        "nei",
        "na",
        "না",
        "কোনো নাই",
        "কোনো নেই",
        "কিছু নাই",
        "কিছু নেই",
        "০",
        "no brothers",
        "no sisters",
        "no brother",
        "no sister",
        "ভাই নেই",
        "বোন নেই",
        "brother nai",
        "sister nai",
    }
)

YES_TOKENS = frozenset(
    {
        "yes",
        "y",
        "yeah",
        "yep",
        "sure",
        "ok",
        "okay",
        "true",
        "alive",
        "living",
        "live",
        "হ্যাঁ",
        "হ্যা",
        "ha",
        "haan",
        "haan",
        "ji",
        "j",
        "আছে",
        "জী",
    }
)

NO_TOKENS = frozenset(
    {
        "no",
        "n",
        "nope",
        "false",
        "dead",
        "deceased",
        "passed away",
        "passed",
        "died",
        "not alive",
        "no more",
        "maraa",
        "maragachhe",
        "মারা",
        "মৃত",
        "ইন্তেকাল",
        "নাই",
        "নেই",
        "না",
    }
)

NA_TOKENS = frozenset(
    {
        "n/a",
        "na",
        "none",
        "not applicable",
        "not studying",
        "no job",
        "unemployed",
        "student",
        "skip",
        "nil",
        "প্রযোজ্য নয়",
        "প্রযোজ্য নয়",
        "পড়ছি না",
        "পড়ছি না",
    }
)

WORD_NUMBERS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "ek": 1,
    "dui": 2,
    "tin": 3,
    "char": 4,
    "pach": 5,
    "panch": 5,
    "choy": 6,
    "chhoy": 6,
    "sat": 7,
    "aat": 8,
    "noy": 9,
    "dosh": 10,
    "das": 10,
    "এক": 1,
    "দুই": 2,
    "তিন": 3,
    "চার": 4,
    "পাঁচ": 5,
    "ছয়": 6,
    "সাত": 7,
    "আট": 8,
    "নয়": 9,
    "দশ": 10,
}

BN_DIGIT = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def question_type(key: str) -> QuestionType:
    if key == GENDER_KEY:
        return "gender"
    if key in COUNT_KEYS:
        return "count"
    if key in YES_NO_ALIVE_KEYS:
        return "yes_no_alive"
    if key in YES_NO_KEYS:
        return "yes_no"
    if key in OPTIONAL_KEYS:
        return "optional"
    return "text"


def requester_gender(answers: dict[str, Any] | None) -> str | None:
    return infer_gender_from_answers(answers or {})


def _normalize_token(text: str) -> str:
    return text.strip().lower().translate(BN_DIGIT)


def parse_count(text: str) -> int | None:
    raw = _normalize_token(text)
    if not raw:
        return None
    if raw in ZERO_TOKENS:
        return 0
    if raw in WORD_NUMBERS:
        return WORD_NUMBERS[raw]
    for word, num in WORD_NUMBERS.items():
        if word in raw.split():
            return num
    digits = re.findall(r"\d+", raw)
    if digits:
        return int(digits[0])
    if any(z in raw for z in ("none", "no ", " nai", " nei", " নাই", " নেই")):
        return 0
    return None


def parse_yes_no_value(text: str) -> bool | None:
    raw = _normalize_token(text)
    if raw in YES_TOKENS:
        return True
    if raw in NO_TOKENS:
        return False
    if raw.startswith("yes"):
        return True
    if raw.startswith("no"):
        return False
    return None


def parse_optional(text: str) -> str | None:
    raw = _normalize_token(text)
    if raw in NA_TOKENS:
        return "N/A"
    if raw:
        return text.strip()
    return None


def is_na_answer(value: Any) -> bool:
    if value is None:
        return True
    t = str(value).strip().lower()
    return t in {"", "n/a", "na", "none", "nil"}


def is_question_applicable(key: str, answers: dict[str, Any] | None) -> bool:
    ans = answers or {}

    if key in FEMALE_ONLY_KEYS:
        gender = requester_gender(ans)
        if gender == "male":
            return False
        if gender is None and key == "niqab_since":
            return False

    if key == "brothers_info":
        count = parse_count(str(ans.get("brothers_count", "")))
        return count is not None and count > 0

    if key == "sisters_info":
        count = parse_count(str(ans.get("sisters_count", "")))
        return count is not None and count > 0

    if key == "father_profession":
        alive = parse_yes_no_value(str(ans.get("father_alive", "")))
        return alive is True

    if key == "mother_profession":
        alive = parse_yes_no_value(str(ans.get("mother_alive", "")))
        return alive is True

    return True


def applicable_biodata_indices(answers: dict[str, Any] | None) -> list[int]:
    return [i for i, q in enumerate(BIODATA_QUESTIONS) if is_question_applicable(q["key"], answers)]


def biodata_step_index_for_key(key: str) -> int:
    for i, q in enumerate(BIODATA_QUESTIONS):
        if q["key"] == key:
            return i
    raise KeyError(key)


def first_unanswered_biodata_step(answers: dict[str, Any] | None) -> int:
    ans = answers or {}
    for i, q in enumerate(BIODATA_QUESTIONS):
        if not is_question_applicable(q["key"], ans):
            continue
        val = ans.get(q["key"])
        if val is None or not str(val).strip():
            return i
    return len(BIODATA_QUESTIONS)


def next_biodata_step_after(current_index: int, answers: dict[str, Any] | None) -> int | None:
    ans = answers or {}
    for i in range(current_index + 1, len(BIODATA_QUESTIONS)):
        if is_question_applicable(BIODATA_QUESTIONS[i]["key"], ans):
            return i
    return None


def biodata_progress_counts(answers: dict[str, Any] | None) -> tuple[int, int]:
    ans = answers or {}
    applicable = [q for q in BIODATA_QUESTIONS if is_question_applicable(q["key"], ans)]
    answered = sum(
        1
        for q in applicable
        if (ans.get(q["key"]) is not None and str(ans.get(q["key"])).strip())
    )
    return answered, len(applicable)


def biodata_is_complete(answers: dict[str, Any] | None) -> bool:
    return first_unanswered_biodata_step(answers) >= len(BIODATA_QUESTIONS)


def apply_auto_skips(answers: dict[str, Any], key: str) -> None:
    """Drop dependent answers when a parent answer makes follow-ups irrelevant."""
    if key == "brothers_count":
        count = parse_count(str(answers.get("brothers_count", "")))
        if count is not None and count <= 0:
            answers.pop("brothers_info", None)
    elif key == "sisters_count":
        count = parse_count(str(answers.get("sisters_count", "")))
        if count is not None and count <= 0:
            answers.pop("sisters_info", None)
    elif key == "father_alive":
        alive = parse_yes_no_value(str(answers.get("father_alive", "")))
        if alive is False:
            answers.pop("father_profession", None)
    elif key == "mother_alive":
        alive = parse_yes_no_value(str(answers.get("mother_alive", "")))
        if alive is False:
            answers.pop("mother_profession", None)
    elif key == GENDER_KEY:
        if requester_gender(answers) == "male":
            answers.pop("niqab_since", None)


def normalize_biodata_answer(
    key: str,
    raw: str,
    *,
    locale: str = "en",
    answers: dict[str, Any] | None = None,
) -> tuple[str | None, str | None]:
    from app.localized import flow

    text = raw.strip()
    if not text:
        return None, flow(locale, "answer_required")

    qtype = question_type(key)

    if qtype == "gender":
        g = infer_gender_from_answers({"biodata_type": text})
        if not g and not normalize_gender_literal(text):
            return None, flow(locale, "biodata_type_invalid")
        return text, None

    if qtype == "count":
        count = parse_count(text)
        if count is None:
            return None, flow(locale, "count_invalid")
        return str(count), None

    if qtype in ("yes_no", "yes_no_alive"):
        yn = parse_yes_no_value(text)
        if yn is None:
            return None, flow(locale, "yes_no_required")
        return "Yes" if yn else "No", None

    if qtype == "optional":
        val = parse_optional(text)
        if val is None:
            return None, flow(locale, "answer_required")
        return val, None

    return text, None


def compute_biodata_resume_step(answers: dict[str, Any] | None) -> int:
    return first_unanswered_biodata_step(answers)


def prompt_position_for_index(catalog_index: int, answers: dict[str, Any] | None) -> tuple[int, int]:
    """1-based position and total among currently applicable biodata questions."""
    indices = applicable_biodata_indices(answers)
    if catalog_index not in indices:
        total = len(indices) or len(BIODATA_QUESTIONS)
        return 1, total
    return indices.index(catalog_index) + 1, len(indices)
