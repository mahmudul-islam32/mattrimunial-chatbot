"""Load chat and full biodata questions from JSON."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, TypedDict

from app.i18n_bn import SECTIONS_BN

DATA_PATH = Path(__file__).resolve().parent / "data" / "chat_questions.json"


class QuestionDict(TypedDict):
    key: str
    section: str
    prompt: str


@lru_cache(maxsize=1)
def _raw_catalog() -> dict[str, Any]:
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def reload_catalog() -> None:
    """Clear cached catalog (useful after editing chat_questions.json in dev)."""
    _raw_catalog.cache_clear()


def _localize_item(item: dict[str, Any], locale: str) -> QuestionDict:
    section = item["section"]
    if locale == "bn":
        section = SECTIONS_BN.get(section, section)
    prompt = item["prompt_bn"] if locale == "bn" else item["prompt_en"]
    return {"key": item["key"], "section": section, "prompt": prompt}


def get_basic_intro_questions(locale: str = "en", *, chat_only: bool = True) -> list[QuestionDict]:
    items = _raw_catalog()["basic_intro"]
    if chat_only:
        items = [i for i in items if i.get("chat", True)]
    return [_localize_item(i, locale) for i in items]


def get_biodata_items_raw(*, chat_only: bool | None = None) -> list[dict[str, Any]]:
    items = list(_raw_catalog()["biodata"])
    if chat_only is True:
        return [i for i in items if i.get("chat")]
    if chat_only is False:
        return [i for i in items if not i.get("chat")]
    return items


def get_chat_biodata_questions(locale: str = "en") -> list[QuestionDict]:
    return [_localize_item(i, locale) for i in get_biodata_items_raw(chat_only=True)]


def get_all_biodata_questions(locale: str = "en") -> list[QuestionDict]:
    return [_localize_item(i, locale) for i in _raw_catalog()["biodata"]]


def get_question_item(key: str) -> dict[str, Any] | None:
    for item in _raw_catalog()["basic_intro"] + _raw_catalog()["biodata"]:
        if item["key"] == key:
            return item
    return None


def all_chat_questions(locale: str = "en") -> list[QuestionDict]:
    return get_basic_intro_questions(locale) + get_chat_biodata_questions(locale)


# English chat biodata list used for step indices in the rule engine.
BIODATA_QUESTIONS: list[QuestionDict] = get_chat_biodata_questions("en")
