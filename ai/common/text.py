"""Text and skill helpers kept behaviorally aligned with the recovered notebook."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from typing import Any


def is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).replace("\x0c", " ")
    return re.sub(r"\s+", " ", text).strip()


def clean_text_preserve_lines(value: Any) -> str:
    """Clean whitespace within lines but preserve newlines for section detection.

    Normalises form-feeds to spaces, collapses runs of spaces/tabs inside each
    line to a single space, strips leading/trailing whitespace from each line,
    and removes completely empty lines — all while keeping the inter-line
    ``\\n`` structure that :func:`extract_sections_from_text` relies on.
    """
    if value is None:
        return ""
    text = str(value).replace("\x0c", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def normalize_skill(value: Any) -> str:
    if is_missing(value):
        return ""
    skill = str(value).strip().lower()
    skill = re.sub(r"[^a-z0-9\s\+\#\.]", " ", skill)
    return re.sub(r"\s+", " ", skill).strip()


def normalize_role(value: Any) -> str:
    if is_missing(value):
        return ""
    return re.sub(r"\s+", " ", str(value).strip().lower())


def build_skill_alias_map(skills_frame: Any, split_pattern: str = r"[|,;/]") -> dict[str, str]:
    """Build the notebook's preferred-label alias map.

    Some early cells split only on ``|``. Services using those exact cells pass
    ``r"\\|"``; later source cells use the default pattern.
    """
    aliases: dict[str, str] = {}
    for _, row in skills_frame.iterrows():
        preferred = normalize_skill(row.get("preferred_label", row.get("skill_name", "")))
        skill_name = normalize_skill(row.get("skill_name", ""))
        alt_labels = row.get("alternative_labels", "")
        if skill_name:
            aliases[skill_name] = preferred or skill_name
        if preferred:
            aliases[preferred] = preferred
        if not is_missing(alt_labels) and str(alt_labels).strip():
            for alias in re.split(split_pattern, str(alt_labels)):
                alias = normalize_skill(alias)
                if alias:
                    aliases[alias] = preferred or alias
    return aliases


def standardize_skill(value: Any, aliases: dict[str, str]) -> str:
    skill = normalize_skill(value)
    return aliases.get(skill, skill) if skill else ""


def parse_skill_string(value: Any, aliases: dict[str, str]) -> set[str]:
    """Notebook behavior: role-dataset skills are split on commas only."""
    if is_missing(value):
        return set()
    return {standardize_skill(skill, aliases) for skill in re.split(r"[|,;/]", str(value)) if standardize_skill(skill, aliases)}


def parse_user_skills(value: str | Iterable[str] | None, aliases: dict[str, str]) -> set[str]:
    values = value if isinstance(value, list) else str(value or "").split(",")
    return {standardize_skill(skill, aliases) for skill in values if standardize_skill(skill, aliases)}


def extract_sections_from_text(text: str) -> dict[str, str]:
    section_headers = {
        "summary", "objective", "skills", "technical skills", "education",
        "experience", "work experience", "projects", "certifications",
        "awards", "additional information", "contact",
    }
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    sections: dict[str, list[str]] = {"header": []}
    current_section = "header"
    for line in lines:
        lower_line = line.lower().strip(":")
        if lower_line in section_headers:
            current_section = lower_line
            sections[current_section] = []
        else:
            sections.setdefault(current_section, []).append(line)
    return {key: "\n".join(value).strip() for key, value in sections.items()}

