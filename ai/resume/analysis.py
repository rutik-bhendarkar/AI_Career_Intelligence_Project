"""Recovered rule-based ATS/JD/resume analysis, with optional Gemini review."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

from ai.career_recommendation.artifacts import CareerArtifacts
from ai.common.data import CareerDataRepository
from ai.common.gemini import GeminiClient
from ai.common.text import clean_text, extract_sections_from_text, normalize_skill, parse_skill_string


class ResumeAnalysisService:
    def __init__(self, repository: CareerDataRepository, artifacts: CareerArtifacts, gemini: GeminiClient | None = None) -> None:
        self._repository = repository
        self._artifacts = artifacts
        self._gemini = gemini

    def _alias_map(self) -> dict[str, str]:
        return self._repository.alias_map(r"[|,;/]")

    def _role_skill_map(self) -> dict[str, dict[str, int]]:
        return self._repository.role_skill_map(r"[|,;/]")

    def _skill_catalog(self) -> set[str]:
        aliases = self._alias_map()
        return set(aliases)

    @staticmethod
    def _resume_text_and_sections(resume_input: dict[str, Any] | str) -> tuple[str, dict[str, str]]:
        if isinstance(resume_input, dict):
            raw_text = resume_input.get("raw_text", "")
            # Sections are detected from the original (newline-preserving) text;
            # only the keyword-matching text is whitespace-normalized downstream.
            sections = resume_input.get("sections") or extract_sections_from_text(raw_text)
            return raw_text, sections
        text = clean_text(str(resume_input))
        return text, extract_sections_from_text(text)

    def role_keywords(self, target_role: str, top_n: int = 30) -> list[str]:
        role = normalize_skill(target_role)
        role_map, aliases = self._role_skill_map(), self._alias_map()
        if role not in role_map:
            return []
        keywords = [skill for skill, _ in sorted(role_map[role].items(), key=lambda item: item[1], reverse=True)[:top_n]]
        keywords.extend(token for token in re.split(r"[\s/,-]+", role) if len(token) > 2)
        result: list[str] = []
        for keyword in keywords:
            standardized = aliases.get(normalize_skill(keyword), normalize_skill(keyword))
            if standardized and standardized not in result:
                result.append(standardized)
        return result

    @staticmethod
    def extract_found_keywords(text: str, keywords: list[str] | set[str]) -> list[str]:
        text_clean = normalize_skill(text)
        found: list[str] = []
        for keyword in sorted(keywords, key=len, reverse=True):
            normalized = normalize_skill(keyword)
            if normalized and re.search(r"\b" + re.escape(normalized) + r"\b", text_clean):
                found.append(normalized)
        return found

    def _keyword_score(self, resume_text: str, target_role: str, top_n_keywords: int = 30) -> dict[str, Any]:
        keywords = self.role_keywords(target_role, top_n_keywords)
        if not keywords:
            return {"keyword_score": 0.0, "matched_keywords": [], "missing_keywords": [], "all_keywords": []}
        matched = self.extract_found_keywords(resume_text, keywords)
        missing = [keyword for keyword in keywords if keyword not in matched]
        weights = self._role_skill_map().get(normalize_skill(target_role), {})
        total = sum(weights.get(keyword, 1) for keyword in keywords)
        base = sum(weights.get(keyword, 1) for keyword in matched) / total * 100 if total else 0.0
        bonus = min(len(self.extract_found_keywords(resume_text, self._skill_catalog())) * 0.4, 8)
        return {"keyword_score": round(min(base + bonus, 100), 2), "matched_keywords": matched, "missing_keywords": missing, "all_keywords": keywords}

    @staticmethod
    def _section_score(sections: dict[str, str]) -> dict[str, Any]:
        weights = {"summary": 10, "skills": 20, "education": 15, "projects": 25, "experience": 15, "certifications": 15}
        lowered = {key.lower(): value for key, value in sections.items()}
        present = [section for section in weights if section in lowered and str(lowered[section]).strip()]
        return {"section_score": round(sum(weights[section] for section in present), 2), "present_sections": present, "missing_sections": [section for section in weights if section not in present]}

    @staticmethod
    def _project_score(sections: dict[str, str], readiness: bool = False) -> dict[str, Any]:
        text = sections.get("projects", "") or sections.get("project", "")
        key = "project_readiness_score" if readiness else "project_score"
        notes_key = "project_notes" if readiness else "project_points"
        if not text:
            return {key: 0.0, notes_key: ["No project section found."] if readiness else []}
        cleaned = clean_text(text).lower()
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        verbs = ["built", "developed", "created", "implemented", "designed", "trained", "analyzed", "deployed", "integrated", "optimized", "improved", "compared", "evaluated", "automated", "predicted"]
        patterns = [r"\d+\+?", r"\d+\.\d+", r"\d+\s*%", r"rmse", r"r2", r"accuracy", r"precision", r"recall", r"f1"]
        verb_hits, metric_hits = sum(item in cleaned for item in verbs), sum(bool(re.search(pattern, cleaned)) for pattern in patterns)
        score = (20 if readiness else 25) if len(cleaned) > 50 else 0
        if len(lines) >= 3: score += 20
        if verb_hits >= 3: score += 20
        if metric_hits >= 2: score += 25
        if len(lines) >= 5: score += 15 if readiness else 10
        return {key: round(min(score, 100), 2), notes_key: [f"Project lines: {len(lines)}", f"Action verb hits: {verb_hits}", f"Metric hits: {metric_hits}"]}

    @staticmethod
    def _certification_score(sections: dict[str, str], readiness: bool = False) -> dict[str, Any]:
        text = sections.get("certifications", "") or sections.get("awards", "")
        key = "certification_readiness_score" if readiness else "certification_score"
        if not text:
            return {key: 0.0, "certification_notes": ["No certifications section found."]}
        cleaned = clean_text(text).lower()
        keywords = ["coursera", "ibm", "google", "microsoft", "forage", "geeksforgeeks", "kaggle", "deeplearning.ai", "udemy", "certificate", "certification", "specialization", "internship"]
        hits, lines = sum(keyword in cleaned for keyword in keywords), [line for line in text.split("\n") if line.strip()]
        score = (35 if len(cleaned) > 20 else 0) + (25 if hits >= 1 else 0) + (15 if hits >= 2 else 0) + (25 if len(lines) >= 2 else 0)
        return {key: round(min(score, 100), 2), "certification_notes": [f"Certification keyword hits: {hits}", f"Certification lines: {len(lines)}"]}

    @staticmethod
    def _format_score(parsed: dict[str, Any]) -> dict[str, Any]:
        text = parsed.get("raw_text", "")
        bullets = len(re.findall(r"^[\-â€¢\*]", text, flags=re.MULTILINE))
        length = len(clean_text(text))
        score = (20 if parsed.get("email", "") else 0) + (20 if parsed.get("phone", "") else 0) + (20 if parsed.get("linkedin", "") else 0) + (15 if parsed.get("github", "") else 0) + (15 if bullets >= 5 else 0) + (10 if 1000 <= length <= 7000 else 0)
        return {"format_score": round(min(score, 100), 2), "bullet_count": bullets, "text_length": length}

    def semantic_similarity(self, first: str, second: str) -> float:
        from sklearn.metrics.pairwise import cosine_similarity
        embeddings = self._artifacts.load_sentence_transformer().encode([clean_text(first), clean_text(second)], show_progress_bar=False)
        return round(float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]) * 100, 2)

    def ats_analyzer(self, resume_input: dict[str, Any] | str, target_role: str, job_description: str | None = None, top_n_keywords: int = 30) -> dict[str, Any]:
        text, sections = self._resume_text_and_sections(resume_input)
        role = normalize_skill(target_role)
        keyword, section, project, certification = self._keyword_score(text, role, top_n_keywords), self._section_score(sections), self._project_score(sections), self._certification_score(sections)
        format_result = self._format_score(resume_input if isinstance(resume_input, dict) else {"raw_text": text, "email": "", "phone": "", "linkedin": "", "github": ""})
        jd_score = self.semantic_similarity(text, job_description) if job_description is not None else 0.0
        final = (0.28 * keyword["keyword_score"] + 0.15 * section["section_score"] + 0.15 * project["project_score"] + 0.10 * certification["certification_score"] + 0.12 * format_result["format_score"] + 0.20 * jd_score) if job_description is not None else (0.35 * keyword["keyword_score"] + 0.20 * section["section_score"] + 0.15 * project["project_score"] + 0.10 * certification["certification_score"] + 0.20 * format_result["format_score"])
        final = round(min(final, 100), 2)
        grade = "A+" if final >= 90 else "A" if final >= 80 else "B" if final >= 70 else "C" if final >= 60 else "D"
        suggestions = []
        if keyword["missing_keywords"]: suggestions.append("Add these role-specific keywords: " + ", ".join(keyword["missing_keywords"][:10]))
        if section["missing_sections"]: suggestions.append("Add or improve sections: " + ", ".join(section["missing_sections"]))
        if project["project_score"] < 70: suggestions.append("Rewrite project bullets with numbers, impact, and action verbs.")
        if certification["certification_score"] < 50: suggestions.append("Add 1–3 relevant certifications from Coursera, Google, Microsoft, IBM, or Kaggle.")
        if format_result["format_score"] < 70: suggestions.append("Improve formatting and contact links. Add bullets and measurable achievements.")
        if job_description is not None and jd_score < 60: suggestions.append("Improve alignment with the job description and match more JD keywords.")
        return {"target_role": role, "final_ats_score": final, "grade": grade, "keyword_score": keyword["keyword_score"], "section_score": section["section_score"], "project_score": project["project_score"], "certification_score": certification["certification_score"], "format_score": format_result["format_score"], "jd_score": jd_score, "matched_keywords": keyword["matched_keywords"], "missing_keywords": keyword["missing_keywords"], "present_sections": section["present_sections"], "missing_sections": section["missing_sections"], "project_points": project["project_points"], "certification_notes": certification["certification_notes"], "bullet_count": format_result["bullet_count"], "text_length": format_result["text_length"], "suggestions": suggestions}

    def job_description_matcher(self, resume_input: dict[str, Any] | str, job_description: str, target_role: str | None = None) -> dict[str, Any]:
        text, sections = self._resume_text_and_sections(resume_input)
        aliases = self._alias_map()
        catalog = list(aliases)
        jd_text = clean_text(job_description)
        jd_skills = self.extract_found_keywords(jd_text, catalog)
        matched = self.extract_found_keywords(text, jd_skills)
        keyword_score = round(len(matched) / len(jd_skills) * 100, 2) if jd_skills else 0.0
        section = self._section_score(sections)
        semantic = self.semantic_similarity(text, jd_text)
        role_result: dict[str, Any] | None = None
        if target_role is not None:
            role = normalize_skill(target_role)
            weights = self._role_skill_map().get(role, {})
            keywords = sorted(weights, key=lambda skill: weights[skill], reverse=True)
            role_matched = self.extract_found_keywords(text, keywords)
            total = sum(weights.get(skill, 1) for skill in keywords)
            score = round(sum(weights.get(skill, 1) for skill in role_matched) / total * 100, 2) if total else 0.0
            role_result = {"role_fit_score": score, "role_keywords": keywords, "matched_role_keywords": role_matched, "missing_role_keywords": [skill for skill in keywords if skill not in role_matched]}
        final = 0.40 * semantic + 0.30 * keyword_score + 0.20 * section["section_score"] + 0.10 * role_result["role_fit_score"] if role_result is not None else 0.50 * semantic + 0.30 * keyword_score + 0.20 * section["section_score"]
        suggestions = []
        missing = [skill for skill in jd_skills if skill not in matched]
        if missing: suggestions.append("Add missing JD keywords: " + ", ".join(missing[:10]))
        if section["missing_sections"]: suggestions.append("Improve missing resume sections: " + ", ".join(section["missing_sections"]))
        if semantic < 60: suggestions.append("Rewrite resume to better reflect the job description language.")
        if role_result is not None and role_result["role_fit_score"] < 70: suggestions.append("Strengthen role-specific skills and project alignment.")
        return {"final_match_score": round(min(final, 100), 2), "semantic_score": semantic, "keyword_score": keyword_score, "section_score": section["section_score"], "role_fit_score": role_result["role_fit_score"] if role_result else None, "matched_keywords": matched, "missing_keywords": missing, "present_sections": section["present_sections"], "missing_sections": section["missing_sections"], "role_keywords": role_result["role_keywords"] if role_result else [], "matched_role_keywords": role_result["matched_role_keywords"] if role_result else [], "missing_role_keywords": role_result["missing_role_keywords"] if role_result else [], "job_description_skills": jd_skills, "suggestions": suggestions, "target_role": target_role}

    def review_with_gemini(self, resume_text: str, target_role: str, extracted_skills: list[str]) -> str:
        if self._gemini is None:
            raise RuntimeError("Gemini client was not configured for resume review.")
        return self._gemini.text(prompt=f"""Target Role: {target_role}\n\nExtracted Skills:\n{", ".join(extracted_skills)}\n\nResume Text:\n{resume_text}\n\nPlease provide:\n1. Overall resume score out of 100\n2. Strengths\n3. Weak points\n4. Missing keywords for this role\n5. Rewrite suggestions for summary\n6. Rewrite suggestions for 3 project bullets\n7. Final ATS improvement tips""", system_instruction="""You are a senior recruiter and resume reviewer for ML, AI, Data Science, and Data Analyst roles.\nBe specific, practical, and concise.\nFocus on ATS, weak sections, missing keywords, and impact-based bullet points.""", temperature=0.3, max_output_tokens=1600)
