"""Exact weighted role-skill comparison and readiness behavior."""

from __future__ import annotations

from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.text import normalize_skill, parse_user_skills


class SkillGapService:
    """The notebook's primary=3, secondary=2, tools=1 skill-gap algorithms."""

    def __init__(self, repository: CareerDataRepository) -> None:
        self._repository = repository

    def _maps(self) -> tuple[dict[str, str], dict[str, dict[str, int]]]:
        # The original skill-gap/readiness cell splits aliases only on '|'.
        aliases = self._repository.alias_map(r"\|")
        return aliases, self._repository.role_skill_map(r"\|")

    def role_requirements(self, target_role: str, top_n: int = 20) -> list[dict[str, Any]]:
        role = normalize_skill(target_role)
        _, role_map = self._maps()
        if role not in role_map:
            return []
        return [
            {"skill": skill, "weight": weight}
            for skill, weight in sorted(role_map[role].items(), key=lambda item: item[1], reverse=True)[:top_n]
        ]

    def analyze(self, target_role: str, user_skill_input: str | list[str] | None, top_n_missing: int = 10) -> dict[str, Any]:
        role = normalize_skill(target_role)
        aliases, role_map = self._maps()
        user_skills = parse_user_skills(user_skill_input, aliases)
        if role not in role_map:
            return {"error": f"Role '{role}' not found in dataset."}
        required = role_map[role]
        required_skills = set(required)
        matched = sorted(user_skills & required_skills)
        missing = sorted(required_skills - user_skills)
        total_weight = sum(required.values())
        matched_weight = sum(required[skill] for skill in matched)
        readiness = round((matched_weight / total_weight) * 100, 2) if total_weight else 0.0
        priority = sorted(((skill, required[skill]) for skill in missing), key=lambda item: item[1], reverse=True)[:top_n_missing]
        return {
            "target_role": role,
            "user_skills": sorted(user_skills),
            "required_skills": sorted(required_skills),
            "matched_skills": matched,
            "missing_skills": missing,
            "readiness_score": readiness,
            "priority_missing_skills": [{"missing_skill": skill, "importance_weight": weight} for skill, weight in priority],
            "role_requirements": self.role_requirements(role, top_n=30),
        }

    def calculate_readiness(self, target_role: str, user_skill_input: str | list[str] | None) -> dict[str, Any]:
        result = self.analyze(target_role, user_skill_input)
        if "error" in result:
            return result
        extra = sorted(set(result["user_skills"]) - set(result["required_skills"]))
        bonus = min(len(extra) * 1.5, 10)
        return {
            "target_role": result["target_role"],
            "user_skills": result["user_skills"],
            "required_skills": result["required_skills"],
            "matched_skills": result["matched_skills"],
            "missing_skills": result["missing_skills"],
            "extra_skills": extra,
            "base_readiness_score": result["readiness_score"],
            "final_readiness_score": round(min(result["readiness_score"] + bonus, 100), 2),
        }

    def compare_roles(self, user_skill_input: str | list[str] | None, top_roles: int = 5) -> list[dict[str, Any]]:
        aliases, role_map = self._maps()
        user_skills = parse_user_skills(user_skill_input, aliases)
        rows = []
        for role, requirements in role_map.items():
            required = set(requirements)
            matched = user_skills & required
            total_weight = sum(requirements.values())
            score = round((sum(requirements[skill] for skill in matched) / total_weight) * 100, 2) if total_weight else 0.0
            rows.append({"role": role, "score": score, "matched_count": len(matched), "missing_count": len(required - user_skills)})
        return sorted(rows, key=lambda row: row["score"], reverse=True)[:top_roles]

    def what_if_simulation(self, target_role: str, user_skill_input: str | list[str] | None, new_skill: str) -> dict[str, Any]:
        base = self.calculate_readiness(target_role, user_skill_input)
        if "error" in base:
            return base
        aliases, _ = self._maps()
        skills = set(base["user_skills"])
        standardized = parse_user_skills([new_skill], aliases)
        skills.update(standardized)
        updated = self.calculate_readiness(target_role, list(skills))
        return {
            "target_role": base["target_role"],
            "current_score": base["final_readiness_score"],
            "new_skill": next(iter(standardized), ""),
            "new_score": updated["final_readiness_score"],
            "improvement": round(updated["final_readiness_score"] - base["final_readiness_score"], 2),
            "missing_skills_before": base["missing_skills"],
            "missing_skills_after": updated["missing_skills"],
        }
