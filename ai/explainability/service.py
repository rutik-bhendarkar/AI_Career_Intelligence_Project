"""Role-archetype explainability preserved from recovered notebook cells."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.gemini import GeminiClient
from ai.common.text import normalize_skill, parse_skill_string, parse_user_skills


class ExplainabilityService:
    def __init__(self, repository: CareerDataRepository, gemini: GeminiClient | None = None) -> None:
        self._repository = repository
        self._gemini = gemini

    def _structures(self) -> tuple[dict[str, str], dict[str, dict[str, int]], dict[str, list[set[str]]]]:
        aliases = self._repository.alias_map(r"[|,;/]")
        weighted: defaultdict[str, Counter[str]] = defaultdict(Counter)
        profiles: defaultdict[str, list[set[str]]] = defaultdict(list)
        for _, row in self._repository.frame("career_roles").iterrows():
            role = normalize_skill(row["target_role"])
            primary, secondary, tools = (parse_skill_string(row.get(column, ""), aliases) for column in ("primary_skills", "secondary_skills", "tools"))
            profiles[role].append(primary | secondary | tools)
            for skill in primary: weighted[role][skill] += 3
            for skill in secondary: weighted[role][skill] += 2
            for skill in tools: weighted[role][skill] += 1
        return aliases, {role: dict(values) for role, values in weighted.items()}, dict(profiles)

    def build_role_archetype(self, role: str, min_prevalence: float = .25) -> dict[str, Any]:
        _, _, profiles = self._structures(); key = normalize_skill(role); items = profiles.get(key, [])
        if not items: return {"role": key, "archetype_skills": [], "skill_prevalence": {}}
        counts: Counter[str] = Counter(skill for profile in items for skill in profile); prevalence = {skill: count / len(items) for skill, count in counts.items()}; archetype = {skill for skill, value in prevalence.items() if value >= min_prevalence} or set(counts)
        return {"role": key, "archetype_skills": sorted(archetype), "skill_prevalence": prevalence}

    def overlap_details(self, user_skills_input: str | list[str], target_role: str) -> dict[str, Any]:
        aliases, role_map, _ = self._structures(); role = normalize_skill(target_role); user_skills = parse_user_skills(user_skills_input, aliases); archetype = self.build_role_archetype(role); required = set(archetype["archetype_skills"]); matched, missing, extra = sorted(user_skills & required), sorted(required - user_skills), sorted(user_skills - required); weights = role_map.get(role, {}); total = sum(weights.get(skill, 1) for skill in required); overlap = round(sum(weights.get(skill, 1) for skill in matched) / total * 100, 2) if total else 0.0; priority = sorted(((skill, weights.get(skill, 1), archetype["skill_prevalence"].get(skill, 0.0)) for skill in missing), key=lambda item: (item[1], item[2]), reverse=True)
        return {"role": role, "user_skills": sorted(user_skills), "archetype_skills": sorted(required), "matched_skills": matched, "missing_skills": missing, "extra_skills": extra, "overlap_percentage": overlap, "missing_priority": [{"skill": skill, "importance_weight": weight, "prevalence": prevalence} for skill, weight, prevalence in priority]}

    def build_summary(self, user_skills_input: str | list[str], target_role: str) -> dict[str, Any]:
        details = self.overlap_details(user_skills_input, target_role)
        if not details["archetype_skills"]: return {"error": f"No role archetype could be built for '{target_role}'."}
        matched_text = ", ".join(details["matched_skills"][:5]) if details["matched_skills"] else "No strong direct skill match"; missing_text = ", ".join(item["skill"] for item in details["missing_priority"][:5]) if details["missing_priority"] else "No major gaps"
        return {"target_role": details["role"], "overlap_percentage": details["overlap_percentage"], "matched_skills": details["matched_skills"], "missing_skills": details["missing_skills"], "extra_skills": details["extra_skills"], "matched_text": matched_text, "missing_text": missing_text, "reason_text": f"Because your profile contains {matched_text}, which overlap with {details['overlap_percentage']}% of successful {target_role} profiles.", "gap_text": f"Missing {missing_text}."}

    def explainability_module(self, user_skills_input: str | list[str], target_role: str, include_gemini: bool = False, extra_instructions: str = "") -> dict[str, Any]:
        summary = self.build_summary(user_skills_input, target_role)
        if "error" in summary: return summary
        report = {key: summary[key] for key in ["target_role", "overlap_percentage", "matched_skills", "missing_skills", "extra_skills", "reason_text", "gap_text"]}
        if include_gemini:
            if self._gemini is None: raise RuntimeError("Gemini client was not configured for explainability narration.")
            report["gemini_explanation"] = self._gemini.text(prompt=f"""Target Role: {summary['target_role']}\n\nReason:\n{summary['reason_text']}\n\nSkill Gaps:\n{summary['gap_text']}\n\nMatched Skills:\n{", ".join(summary['matched_skills'])}\n\nMissing Skills:\n{", ".join(summary['missing_skills'])}\n\nExtra Skills:\n{", ".join(summary['extra_skills'])}\n\nPlease generate:\n1. Why this role was suggested\n2. Why the current profile fits partially\n3. Which missing skills matter most\n4. What the user should do next\n5. A short motivating closing sentence\n\nImportant:\n- Mention the overlap percentage\n- Mention the strongest matched skills\n- Mention the top missing skills\n- Keep it concise enough for a dashboard card\n\nExtra instructions:\n{extra_instructions}""", system_instruction="""You are an expert career advisor.\nExplain why a role was suggested in simple, recruiter-friendly language.\nDo not invent facts.\nKeep the tone clear, encouraging, and practical.""", temperature=.4, max_output_tokens=1200)
        return report

    @staticmethod
    def explain_resume_version_choice(parsed_resume: dict[str, Any], target_role_key: str, generated_resume_text: str) -> dict[str, Any]:
        focus_map = {"machine learning": ["modeling", "deployment", "feature engineering", "mlops"], "data scientist": ["eda", "statistics", "model evaluation", "business insights"], "data analyst": ["sql", "dashboards", "excel", "business analysis"], "nlp": ["nlp", "embeddings", "transformers", "text processing"]}; key = normalize_skill(target_role_key); focus = focus_map.get(key, []); text = generated_resume_text.lower(); improvements = {"machine learning": ["Highlight deployment and model evaluation.", "Use action verbs like built, trained, deployed, optimized.", "Mention Flask, APIs, and real-world datasets."], "data scientist": ["Highlight statistics, EDA, and feature engineering.", "Show impact using metrics like RMSE, R², accuracy.", "Mention business insights from data."], "data analyst": ["Highlight SQL, Power BI, Tableau, Excel.", "Mention KPI dashboards and trend analysis.", "Show reporting and stakeholder communication."], "nlp": ["Highlight text processing and embeddings.", "Mention transformers, semantic search, LLM APIs.", "Show chatbot or NLP project experience."]}
        return {"target_role": key, "reason": f"The resume was reshaped for {key} because that role emphasizes {', '.join(focus)}.", "current_skills_found": sorted(parsed_resume.get("skills", []))[:15], "missing_focus_keywords": [item for item in focus if item not in text], "improvements": improvements.get(key, [])}
