"""Question-bank and readiness algorithms copied from recovered Colab cells."""

from __future__ import annotations

import random
import re
from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.errors import InvalidInputError
from ai.common.gemini import GeminiClient
from ai.common.text import clean_text, extract_sections_from_text, normalize_skill, parse_user_skills
from ai.skill_gap.service import SkillGapService


class InterviewService:
    technical_templates = ["Explain {topic} in simple terms.", "How does {topic} work internally?", "What are the advantages and disadvantages of {topic}?", "How would you use {topic} in a real project?", "What common mistakes happen while working with {topic}?", "How do you evaluate the performance of a solution using {topic}?", "Compare {topic} with an alternative approach.", "What are the key parameters, assumptions, or trade-offs in {topic}?"]
    practical_templates = ["Describe a project where you used {topic}. What was the outcome?", "How would you apply {topic} to solve a business problem?", "What dataset or input would you choose to demonstrate {topic}?", "How would you improve a project that uses {topic}?", "What metrics would you use to measure success for {topic}?"]
    hr_templates = ["Tell me about yourself.", "Why do you want to work in this role?", "What is your biggest strength and weakness?", "Describe a challenge you faced and how you solved it.", "Where do you see yourself in the next 3 years?", "Why should we hire you?", "How do you handle pressure and deadlines?", "What kind of team environment helps you perform best?"]
    dsa_templates = ["Implement a solution using {topic}.", "What is the time and space complexity of a common approach to {topic}?", "How would you optimize a brute-force solution for {topic}?", "When would you use {topic} instead of another data structure or algorithm?"]

    def __init__(self, repository: CareerDataRepository, skill_gap: SkillGapService, gemini: GeminiClient | None = None) -> None:
        self._repository = repository
        self._skill_gap = skill_gap
        self._gemini = gemini

    def _aliases(self) -> dict[str, str]:
        return self._repository.alias_map(r"[|,;/]")

    def _role_map(self) -> dict[str, dict[str, int]]:
        return self._repository.role_skill_map(r"[|,;/]")

    def role_keywords(self, target_role: str, top_n: int = 30) -> list[str]:
        role = normalize_skill(target_role)
        requirements = self._role_map().get(role)
        if not requirements:
            return []
        keywords = [skill for skill, _ in sorted(requirements.items(), key=lambda item: item[1], reverse=True)[:top_n]]
        keywords.extend(token for token in re.split(r"[\s/,-]+", role) if len(token) > 2)
        aliases = self._aliases()
        result: list[str] = []
        for keyword in keywords:
            standardized = aliases.get(normalize_skill(keyword), normalize_skill(keyword))
            if standardized and standardized not in result:
                result.append(standardized)
        return result

    @staticmethod
    def assign_difficulty(skill: str, base_level: str = "medium") -> str:
        value = normalize_skill(skill)
        if value in {"tensorflow", "pytorch", "transformers", "docker", "aws", "mlops", "deep learning", "computer vision", "nlp", "bert"}: return "hard"
        if value in {"scikit learn", "pandas", "numpy", "sql", "flask", "power bi", "tableau", "statistics", "feature engineering"}: return "medium"
        return base_level

    def generate_question_bank(self, target_role: str, user_skill_input: str | list[str] | None = None, num_technical: int = 10, num_practical: int = 5, num_hr: int = 5, num_dsa: int = 5) -> dict[str, Any]:
        role = normalize_skill(target_role)
        aliases = self._aliases()
        user_skills = parse_user_skills(user_skill_input, aliases) if user_skill_input is not None else set()
        gap = self._skill_gap.analyze(role, user_skill_input or "")
        missing = [] if "error" in gap else gap["missing_skills"]
        pool = list(dict.fromkeys(self.role_keywords(role) + missing + list(user_skills))) or [role]
        # The notebook uses randomized unique questions. Avoid its possible infinite
        # loop by reporting infeasible custom counts explicitly.
        if num_technical > len(pool) * len(self.technical_templates) or num_practical > len(pool) * len(self.practical_templates) or num_dsa > len(pool) * len(self.dsa_templates):
            raise InvalidInputError("Requested unique question count exceeds the recovered template/topic pool.")
        rng = random.Random()
        def build(templates: list[str], count: int) -> list[str]:
            items: list[str] = []
            while len(items) < count:
                candidate = rng.choice(templates).format(topic=rng.choice(pool))
                if candidate not in items: items.append(candidate)
            return items
        return {"target_role": role, "technical": build(self.technical_templates, num_technical), "practical": build(self.practical_templates, num_practical), "hr": rng.sample(self.hr_templates, min(num_hr, len(self.hr_templates))), "dsa": build(self.dsa_templates, num_dsa), "missing_skills": missing, "topics_used": pool}

    def label_question_difficulty(self, question: str, topic: str | None = None) -> str:
        lower = question.lower()
        if any(marker in lower for marker in ["internally", "complexity", "trade-offs", "performance", "evaluate"]): return "hard"
        if any(marker in lower for marker in ["how does", "compare", "advantages", "disadvantages", "optimize"]): return "medium"
        if any(marker in lower for marker in ["explain", "tell me", "what is", "why do you"]): return "easy"
        return self.assign_difficulty(topic) if topic else "medium"

    @staticmethod
    def generate_answer_hint(question: str) -> str:
        lower = question.lower()
        if "python" in lower: return "Focus on syntax, libraries, common use cases, and examples."
        if "sql" in lower: return "Explain joins, filtering, grouping, subqueries, and optimization."
        if "machine learning" in lower or "ml" in lower: return "Discuss model choice, training, evaluation, and overfitting."
        if "tensorflow" in lower or "pytorch" in lower: return "Mention tensors, layers, training loop, and deployment."
        if "docker" in lower: return "Explain containers, images, portability, and deployment."
        if "aws" in lower: return "Cover cloud deployment, storage, compute, and ML services."
        if "power bi" in lower or "tableau" in lower: return "Mention dashboards, filters, visuals, and stakeholder needs."
        if "nlp" in lower or "transformers" in lower: return "Discuss tokenization, embeddings, transformer architecture, and use cases."
        if "why do you want" in lower: return "Connect your skills, projects, and long-term goals to the role."
        if "strength" in lower or "weakness" in lower: return "Be honest, professional, and show improvement."
        return "Answer clearly with structure, examples, and practical reasoning."

    def build_interview_pack(self, target_role: str, user_skill_input: str | list[str] | None = None) -> dict[str, Any]:
        bank = self.generate_question_bank(target_role, user_skill_input)
        rows = []
        for category in ["technical", "practical", "hr", "dsa"]:
            for question in bank[category]:
                rows.append({"category": category, "question": question, "difficulty": "easy" if category == "hr" else self.label_question_difficulty(question), "topic": question.split(" ")[0] if question else "", "expected_answer_hint": self.generate_answer_hint(question)})
        return {"bank": bank, "questions": rows}

    @staticmethod
    def _resume_text_sections(resume_input: dict[str, Any] | str) -> tuple[str, dict[str, str], dict[str, Any]]:
        if isinstance(resume_input, dict): return clean_text(resume_input.get("raw_text", "")), resume_input.get("sections", {}), resume_input
        text = clean_text(str(resume_input)); sections = extract_sections_from_text(text)
        return text, sections, {"raw_text": text, "email": "", "phone": "", "linkedin": "", "github": "", "leetcode": "", "sections": sections}

    @staticmethod
    def _found(text: str, keywords: list[str] | set[str]) -> list[str]:
        cleaned = normalize_skill(text); return [normalize_skill(keyword) for keyword in sorted(keywords, key=len, reverse=True) if normalize_skill(keyword) and re.search(r"\b" + re.escape(normalize_skill(keyword)) + r"\b", cleaned)]

    def interview_readiness_score(self, resume_input: dict[str, Any] | str, target_role: str, user_skill_input: str | list[str] | None = None) -> dict[str, Any]:
        text, sections, parsed = self._resume_text_sections(resume_input); role = normalize_skill(target_role)
        keywords = self.role_keywords(role); matched_keywords = self._found(text, keywords); missing_keywords = [item for item in keywords if item not in matched_keywords]
        weights = self._role_map().get(role, {}); total = sum(weights.get(item, 1) for item in keywords); base = sum(weights.get(item, 1) for item in matched_keywords) / total * 100 if total else 0.0
        technical = round(min(base + min(len(self._found(text, self._aliases().keys())) * .3, 8), 100), 2)
        project = self._project_readiness(sections); certification = self._certification_readiness(sections); dsa = self._dsa(parsed); communication = self._communication(parsed, sections); experience = self._experience(sections)
        user_skills = parse_user_skills(user_skill_input, self._aliases()) if user_skill_input is not None else parse_user_skills(sections.get("skills", ""), self._aliases())
        gap = self._skill_gap.analyze(role, list(user_skills)); gap_score, missing, matched = (0.0, [], []) if "error" in gap else (gap["readiness_score"], gap["missing_skills"], gap["matched_skills"])
        final = round(min(.30 * technical + .20 * project["project_readiness_score"] + .10 * certification["certification_readiness_score"] + .15 * dsa["dsa_score"] + .10 * communication["communication_score"] + .05 * experience["experience_score"] + .10 * gap_score, 100), 2)
        level = "Excellent" if final >= 90 else "Strong" if final >= 80 else "Moderate" if final >= 70 else "Needs Improvement" if final >= 60 else "Weak"
        suggestions = []
        if missing_keywords: suggestions.append("Revise role-specific concepts: " + ", ".join(missing_keywords[:10]))
        if project["project_readiness_score"] < 70: suggestions.append("Add 1–2 stronger projects with metrics and impact.")
        if certification["certification_readiness_score"] < 50: suggestions.append("Add relevant certifications from Coursera, IBM, Google, Microsoft, or Kaggle.")
        if dsa["dsa_score"] < 50: suggestions.append("Practice DSA and problem-solving; mention solved problems on your resume.")
        if communication["communication_score"] < 70: suggestions.append("Improve formatting, bullet points, and impact statements.")
        if experience["experience_score"] < 40: suggestions.append("Add internship or project experience details with results.")
        if gap_score < 70: suggestions.append("Close the key skill gaps before interviews.")
        return {"target_role": role, "final_interview_readiness_score": final, "level": level, "technical_score": technical, "project_score": project["project_readiness_score"], "certification_score": certification["certification_readiness_score"], "dsa_score": dsa["dsa_score"], "communication_score": communication["communication_score"], "experience_score": experience["experience_score"], "skill_gap_score": gap_score, "matched_skills": matched, "missing_skills": missing, "matched_keywords": matched_keywords, "missing_keywords": missing_keywords, "project_notes": project["project_notes"], "certification_notes": certification["certification_notes"], "dsa_hits": dsa["dsa_hits"], "bullet_count": communication["bullet_count"], "text_length": communication["text_length"], "suggestions": suggestions}

    @staticmethod
    def evaluate_answer(answer: str = "", question: Any = None) -> dict[str, Any]:
        """Return an explainable, deterministic rubric score for one answer.

        This deliberately does not claim factual verification or use an LLM as
        a grading authority. The score measures coverage of the stored question
        and its reference hint, clarity, and evidence in the candidate's own
        answer. Gemini is not called for this safety-critical baseline, so a
        provider outage can never manufacture an evaluation result.
        """
        cleaned = clean_text(answer)
        if not cleaned:
            raise InvalidInputError("answer_text must not be empty.")
        lowered = cleaned.lower()
        injection_markers = ("ignore previous", "ignore all", "system prompt", "developer message", "you are chatgpt", "<system>")
        if any(marker in lowered for marker in injection_markers):
            raise InvalidInputError("Answer contains prompt-injection instructions and cannot be evaluated.")
        question_text = clean_text(getattr(question, "question_text", ""))
        reference = clean_text(getattr(question, "reference_answer", ""))
        expected = getattr(question, "expected_skills", None) or []
        tokens = lambda value: {token for token in re.findall(r"[a-z][a-z0-9+#.]{1,}", value.lower()) if token not in {"with", "that", "this", "from", "into", "your", "have", "will", "would", "what", "when", "where", "which", "about", "using"}}
        answer_tokens = tokens(cleaned)
        reference_tokens = tokens(reference) | tokens(question_text)
        expected_tokens = set().union(*(tokens(str(skill)) for skill in expected)) if expected else set()
        relevance_hits = answer_tokens & reference_tokens
        technical_hits = answer_tokens & expected_tokens
        # A reference hint is deliberately broad, so coverage is capped rather
        # than treated as proof of correctness.
        relevance = min(30.0, round(30 * len(relevance_hits) / max(4, min(12, len(reference_tokens))), 2))
        technical = min(30.0, round(30 * len(technical_hits) / max(1, min(4, len(expected_tokens))), 2)) if expected_tokens else min(30.0, relevance)
        sentences = [item for item in re.split(r"[.!?]+", cleaned) if item.strip()]
        explanation_markers = ("because", "for example", "for instance", "therefore", "trade-off", "first", "then", "finally", "result")
        explanation = min(20.0, 6.0 * min(len(sentences), 2) + 4.0 * sum(marker in lowered for marker in explanation_markers))
        completeness = min(20.0, 20.0 if len(cleaned) >= 280 else len(cleaned) / 14.0)
        score = round(min(100.0, relevance + technical + explanation + completeness), 2)
        strengths = []
        if relevance_hits: strengths.append("Addresses question concepts: " + ", ".join(sorted(relevance_hits)[:5]))
        if technical_hits: strengths.append("Uses expected technical terms: " + ", ".join(sorted(technical_hits)[:5]))
        if len(sentences) >= 2: strengths.append("Provides a multi-step explanation.")
        improvements = []
        if relevance < 20: improvements.append("Directly address the key concepts in the question before adding background.")
        if expected_tokens and technical < 20: improvements.append("Explain the relevant technical concepts and their trade-offs in your own words.")
        if explanation < 12: improvements.append("Add a concrete example and explain why your approach works.")
        if completeness < 15: improvements.append("Use a concise structure: approach, reasoning, example, and outcome.")
        feedback = "Estimated rubric score based on answer coverage and clarity; it is not a verified assessment of real-world competence."
        category_scores = {"relevance": round(relevance, 2), "technical_coverage": round(technical, 2), "explanation_quality": round(explanation, 2), "completeness": round(completeness, 2)}
        return {"score": score, "category_scores": category_scores, "strengths": strengths or ["The answer was submitted for rubric-based review."], "improvements": improvements or ["Continue practising concise, evidence-based explanations."], "feedback": feedback, "suggested_model_answer": reference or "No stored reference answer is available; review the question and explain your approach with an example.", "follow_up_questions": [f"Can you give a concrete example related to: {question_text}" if question_text else "Can you give a concrete example?"], "evaluation_method": "deterministic_rubric"}

    @staticmethod
    def _project_readiness(sections: dict[str, str]) -> dict[str, Any]:
        text = sections.get("projects", "") or sections.get("project", "")
        if not text: return {"project_readiness_score": 0.0, "project_notes": ["No project section found."]}
        cleaned = clean_text(text).lower(); lines = [line for line in text.split("\n") if line.strip()]; verbs = ["built", "developed", "created", "implemented", "designed", "trained", "analyzed", "deployed", "integrated", "optimized", "improved", "compared", "evaluated", "automated", "predicted"]; patterns = [r"\d+\+?", r"\d+\.\d+", r"\d+\s*%", r"rmse", r"r2", r"accuracy", r"precision", r"recall", r"f1"]
        score = (20 if len(cleaned) > 50 else 0) + (20 if len(lines) >= 3 else 0) + (20 if sum(v in cleaned for v in verbs) >= 3 else 0) + (25 if sum(bool(re.search(p, cleaned)) for p in patterns) >= 2 else 0) + (15 if len(lines) >= 5 else 0)
        return {"project_readiness_score": round(min(score, 100), 2), "project_notes": [f"Project lines: {len(lines)}", f"Action verb hits: {sum(v in cleaned for v in verbs)}", f"Metric hits: {sum(bool(re.search(p, cleaned)) for p in patterns)}"]}

    @staticmethod
    def _certification_readiness(sections: dict[str, str]) -> dict[str, Any]:
        text = sections.get("certifications", "") or sections.get("awards", "")
        if not text: return {"certification_readiness_score": 0.0, "certification_notes": ["No certifications section found."]}
        cleaned = clean_text(text).lower(); keywords = ["coursera", "ibm", "google", "microsoft", "forage", "geeksforgeeks", "kaggle", "deeplearning.ai", "udemy", "certificate", "certification", "specialization", "internship"]; hits = sum(k in cleaned for k in keywords); lines = [line for line in text.split("\n") if line.strip()]; score = (35 if len(cleaned) > 20 else 0) + (25 if hits >= 1 else 0) + (15 if hits >= 2 else 0) + (25 if len(lines) >= 2 else 0)
        return {"certification_readiness_score": round(min(score, 100), 2), "certification_notes": [f"Certification keyword hits: {hits}", f"Certification lines: {len(lines)}"]}

    @staticmethod
    def _dsa(parsed: dict[str, Any]) -> dict[str, Any]:
        text = clean_text(parsed.get("raw_text", "")).lower(); keywords = ["dsa", "data structures", "algorithms", "leetcode", "problem solving", "coding", "competitive programming", "recursion", "stack", "queue", "linked list", "tree", "graph", "dynamic programming", "binary search"]; hits = sum(k in text for k in keywords); score = (20 if hits >= 1 else 0) + (20 if hits >= 3 else 0) + (20 if hits >= 5 else 0) + (20 if hits >= 7 else 0) + (10 if parsed.get("leetcode", "") else 0) + (10 if re.search(r"\b\d+\s*problems?\b", text) else 0)
        return {"dsa_score": round(min(score, 100), 2), "dsa_hits": hits}

    @staticmethod
    def _communication(parsed: dict[str, Any], sections: dict[str, str]) -> dict[str, Any]:
        text = clean_text(parsed.get("raw_text", "")); bullets = len(re.findall(r"^[\-â€¢\*]", text, flags=re.MULTILINE)); score = (15 if sections.get("summary", "") else 0) + (15 if sections.get("education", "") else 0) + (20 if sections.get("projects", "") else 0) + (15 if bullets >= 5 else 0) + (15 if 1000 <= len(text) <= 7000 else 0) + (10 if re.search(r"\b(built|developed|implemented|designed|created)\b", text.lower()) else 0) + (10 if re.search(r"\d+\s*%", text) else 0)
        return {"communication_score": round(min(score, 100), 2), "bullet_count": bullets, "text_length": len(text)}

    @staticmethod
    def _experience(sections: dict[str, str]) -> dict[str, Any]:
        text = sections.get("experience", "") or sections.get("work experience", "")
        if not text: return {"experience_score": 0.0, "experience_notes": ["No experience section found."]}
        clean = clean_text(text).lower(); score = (20 if "intern" in clean else 0) + (15 if "project" in clean else 0) + (10 if "role" in clean or "position" in clean else 0) + (30 if re.search(r"\d+\+?\s*years?", clean) else 0) + (20 if re.search(r"\d+\s*months?", clean) else 0) + (15 if re.search(r"\b(built|developed|implemented|designed|optimized)\b", clean) else 0)
        return {"experience_score": round(min(score, 100), 2), "experience_notes": ["Experience section analyzed."]}
