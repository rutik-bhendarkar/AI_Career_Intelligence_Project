"""Rule-based roadmap code retained from the recovered Colab implementation."""

from __future__ import annotations

from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.text import normalize_skill, parse_user_skills, standardize_skill


class RoadmapService:
    def __init__(self, repository: CareerDataRepository) -> None:
        self._repository = repository
        self._cached_maps: tuple[dict[str, str], dict[str, dict[str, int]]] | None = None
        self._metadata_cache: dict[str, dict[str, str]] = {}

    def _maps(self) -> tuple[dict[str, str], dict[str, dict[str, int]]]:
        if self._cached_maps is None:
            aliases = self._repository.alias_map(r"\|")
            self._cached_maps = aliases, self._repository.role_skill_map(r"\|")
        return self._cached_maps

    def skill_metadata(self, skill: str) -> dict[str, str]:
        aliases, _ = self._maps()
        skill = standardize_skill(skill, aliases)
        if skill in self._metadata_cache:
            return self._metadata_cache[skill]
        skills = self._repository.frame("skills")
        if "preferred_label" not in skills.columns:
            result = {"skill": skill, "category": "other", "sub_category": "other", "level": "intermediate", "description": ""}
            self._metadata_cache[skill] = result
            return result
        normalized = skills["preferred_label"].astype(str).map(normalize_skill).eq(skill) | skills["skill_name"].astype(str).map(normalize_skill).eq(skill)
        row = skills[normalized]
        if row.empty:
            result = {"skill": skill, "category": "other", "sub_category": "other", "level": "intermediate", "description": ""}
            self._metadata_cache[skill] = result
            return result
        value = row.iloc[0]
        result = {"skill": skill, "category": str(value.get("category", "other")).lower(), "sub_category": str(value.get("sub_category", "other")).lower(), "level": str(value.get("level", "intermediate")).lower(), "description": str(value.get("description", "")).strip()}
        self._metadata_cache[skill] = result
        return result

    def suggest_practice_task(self, skill: str, category: str, learning_time_variant: bool = False) -> str:
        aliases, _ = self._maps()
        skill = standardize_skill(skill, aliases)
        category = str(category).lower()
        if "programming" in category or skill in ["python", "sql", "java"]:
            return (f"Write 3 small exercises and solve 15 practice problems using {skill}." if learning_time_variant else f"Write 3 small projects using {skill} and solve 15 practice problems.")
        if "machine learning" in category or "ml" in category:
            return (f"Build one basic model with {skill} on a real dataset." if learning_time_variant else f"Implement a basic model in {skill} and evaluate it on a real dataset.")
        if "deep learning" in category or "neural" in category:
            return (f"Train a simple neural network and tune it using {skill}." if learning_time_variant else f"Train a simple neural network using {skill} and tune the hyperparameters.")
        if "data" in category or skill in ["pandas", "numpy"]:
            return (f"Clean and analyze one dataset using {skill}." if learning_time_variant else f"Clean and analyze one dataset using {skill} and document insights.")
        if "visualization" in category or skill in ["power bi", "tableau", "matplotlib", "seaborn"]:
            return (f"Create 2 dashboards or charts using {skill}." if learning_time_variant else f"Build 2 dashboards or charts using {skill} for a sample business dataset.")
        if "cloud" in category or skill in ["aws", "gcp", "azure", "docker"]:
            return (f"Deploy a mini project or containerize an app with {skill}." if learning_time_variant else f"Deploy a mini project or containerize an app using {skill}.")
        if "nlp" in category or skill in ["nlp", "transformers", "tokenization"]:
            return (f"Build a text-processing mini project using {skill}." if learning_time_variant else f"Build a text processing pipeline and one NLP mini project using {skill}.")
        return (f"Study the documentation of {skill} and build one mini project." if learning_time_variant else f"Read the documentation of {skill} and build one mini project.")

    def estimate_weeks_for_skill(self, skill: str, cap: int = 4) -> int:
        metadata = self.skill_metadata(skill)
        if "beginner" in metadata["level"]:
            weeks = 1
        elif "intermediate" in metadata["level"]:
            weeks = 2
        elif "advanced" in metadata["level"] or "expert" in metadata["level"]:
            weeks = 3
        else:
            weeks = 2
        if metadata["category"] in ["deep learning", "nlp", "cloud", "deployment", "modeling"]:
            weeks += 1
        return min(max(weeks, 1), cap)

    def generate_roadmap(self, target_role: str, user_skill_input: str | list[str] | None) -> list[dict[str, Any]]:
        role = normalize_skill(target_role)
        aliases, role_map = self._maps()
        if role not in role_map:
            return [{"error": f"Role '{role}' not found in role_skill_map."}]
        user_skills = parse_user_skills(user_skill_input, aliases)
        required = role_map[role]
        missing = sorted(set(required) - user_skills, key=lambda skill: required.get(skill, 0), reverse=True)
        rows = [{"week": 1, "phase": "Foundation", "skill": "career basics", "topic": f"Understand the target role: {role}", "focus": "Review role expectations, tools, and interview requirements.", "practice_task": "Study 3 job descriptions and note common skill patterns.", "resource": "Job descriptions + roadmap overview"}]
        week = 2
        for skill in missing:
            metadata = self.skill_metadata(skill)
            weeks = self.estimate_weeks_for_skill(skill, cap=4)
            for index in range(weeks):
                phase, topic = ("Core Skill", f"Learn {skill}") if index == 0 else (("Practice", f"Practice and mini project in {skill}") if index == weeks - 1 else ("Practice", f"Deepen {skill}"))
                rows.append({"week": week, "phase": phase, "skill": skill, "topic": topic, "focus": f"{metadata['category'].title()} / {metadata['sub_category'].title()}", "practice_task": self.suggest_practice_task(skill, metadata["category"]), "resource": f"Course / tutorials for {skill}"})
                week += 1
        rows.append({"week": week, "phase": "Project", "skill": role, "topic": f"Build a small end-to-end project for {role}", "focus": "Apply all learned skills in one project.", "practice_task": "Create a GitHub project and write a short README.", "resource": "Your project portfolio"})
        rows.append({"week": week + 1, "phase": "Interview Prep", "skill": role, "topic": "Revise concepts and prepare interview questions", "focus": "Revision + mock interview prep.", "practice_task": "Solve 10 interview questions and review 2 mock cases.", "resource": "Interview question bank"})
        return rows

    def learning_time_estimator(self, target_role: str, user_skill_input: str | list[str] | None) -> dict[str, Any]:
        role = normalize_skill(target_role)
        aliases, role_map = self._maps()
        if role not in role_map:
            return {"error": f"Role '{role}' not found in role_skill_map."}
        user_skills = parse_user_skills(user_skill_input, aliases)
        required = role_map[role]
        matched, missing = sorted(user_skills & set(required)), sorted(set(required) - user_skills)
        rows, total_weeks = [], 0
        for skill in missing:
            metadata = self.skill_metadata(skill)
            weeks = self.estimate_weeks_for_skill(skill, cap=6)
            total_weeks += weeks
            rows.append({"target_role": role, "skill": skill, "category": metadata["category"], "sub_category": metadata["sub_category"], "level": metadata["level"], "estimated_weeks": weeks, "estimated_days": weeks * 7, "importance_weight": required.get(skill, 0), "description": metadata["description"], "practice_task": self.suggest_practice_task(skill, metadata["category"], learning_time_variant=True)})
        rows.sort(key=lambda row: (row["importance_weight"], row["estimated_weeks"]), reverse=True)
        buffer = max(1, round(total_weeks * 0.15))
        return {"target_role": role, "user_skills": sorted(user_skills), "required_skills": sorted(required), "matched_skills": matched, "missing_skills": missing, "skill_time": rows, "raw_total_weeks": total_weeks, "buffer_weeks": buffer, "final_total_weeks": total_weeks + buffer, "final_total_days": (total_weeks + buffer) * 7}

    def build_learning_roadmap(self, learning_result: dict[str, Any]) -> list[dict[str, Any]] | dict[str, Any]:
        if "error" in learning_result:
            return learning_result
        rows = [{"week": 1, "skill": "foundation", "topic": f"Understand target role: {learning_result['target_role']}", "hours": 6, "goal": "Study job descriptions and required skill patterns."}]
        if not learning_result["skill_time"]:
            rows.append({"week": 2, "skill": "none", "topic": "No major skill gaps found", "hours": 4, "goal": "Revise projects and prepare interview questions."})
            return rows
        week = 2
        for item in learning_result["skill_time"]:
            for index in range(int(item["estimated_weeks"])):
                topic = f"Learn {item['skill']}" if index == 0 else (f"Practice and mini project in {item['skill']}" if index == item["estimated_weeks"] - 1 else f"Deepen {item['skill']}")
                rows.append({"week": week, "skill": item["skill"], "topic": topic, "hours": 8, "goal": item["practice_task"]})
                week += 1
        rows.extend([{"week": week, "skill": "project", "topic": f"Build end-to-end project for {learning_result['target_role']}", "hours": 10, "goal": "Apply all learned skills in one portfolio project."}, {"week": week + 1, "skill": "revision", "topic": "Interview revision", "hours": 6, "goal": "Revise concepts, projects, and mock interview questions."}])
        return rows
