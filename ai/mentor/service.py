"""Stateless mentor prompts; conversation state belongs to the caller/database."""

from __future__ import annotations

from typing import Any

from ai.common.gemini import GeminiClient


class MentorService:
    def __init__(self, gemini: GeminiClient) -> None:
        self._gemini = gemini

    @staticmethod
    def build_career_context(parsed_resume: dict[str, Any] | None = None, target_role: str = "", role_recommendations: list[dict[str, Any]] | None = None, skill_gap_result: dict[str, Any] | None = None, ats_report: dict[str, Any] | None = None, interview_readiness: dict[str, Any] | None = None, jd_match_report: dict[str, Any] | None = None) -> str:
        context: list[str] = [f"TARGET ROLE: {target_role}"] if target_role else []
        if parsed_resume:
            context += ["RESUME SUMMARY:", f"Name: {parsed_resume.get('name', '')}", f"Skills: {', '.join(parsed_resume.get('skills', [])) if isinstance(parsed_resume.get('skills', []), list) else parsed_resume.get('skills', '')}", f"Education: {parsed_resume.get('education', '')}", f"Experience: {parsed_resume.get('experience', '')}", f"Projects: {str(parsed_resume.get('sections', {}).get('projects', ''))[:1000]}", ""]
        if role_recommendations: context += ["TOP ROLE RECOMMENDATIONS:", "\n".join(str(row) for row in role_recommendations), ""]
        if skill_gap_result: context += ["SKILL GAP RESULT:", f"Target Role: {skill_gap_result.get('target_role', target_role)}", f"Matched Skills: {', '.join(skill_gap_result.get('matched_skills', []))}", f"Missing Skills: {', '.join(skill_gap_result.get('missing_skills', []))}", f"Readiness Score: {skill_gap_result.get('readiness_score', '')}", ""]
        if ats_report: context += ["ATS REPORT:", f"Score: {ats_report.get('final_ats_score', '')}", f"Grade: {ats_report.get('grade', '')}", f"Matched Keywords: {', '.join(ats_report.get('matched_keywords', []))}", f"Missing Keywords: {', '.join(ats_report.get('missing_keywords', []))}", ""]
        if interview_readiness: context += ["INTERVIEW READINESS:", f"Final Score: {interview_readiness.get('final_interview_readiness_score', '')}", f"Level: {interview_readiness.get('level', '')}", f"Suggestions: {' | '.join(interview_readiness.get('suggestions', []))}", ""]
        if jd_match_report: context += ["JOB DESCRIPTION MATCH REPORT:", f"Final Match Score: {jd_match_report.get('final_match_score', '')}", f"Matched Keywords: {', '.join(jd_match_report.get('matched_keywords', []))}", f"Missing Keywords: {', '.join(jd_match_report.get('missing_keywords', []))}", ""]
        return "\n".join(context).strip()

    def career_reply(self, user_message: str, *, conversation_history: list[dict[str, str]] | None = None, **context_values: Any) -> str:
        context = self.build_career_context(**context_values); history = "\n".join(f"{item.get('role', 'user').upper()}: {item.get('content', '')}" for item in (conversation_history or [])[-6:])
        return self._gemini.text(prompt=f"""CONTEXT:\n{context}\n\nCONVERSATION HISTORY:\n{history}\n\nUSER QUESTION:\n{user_message}\n\nAnswer as a career coach.\nIf the user asks about:\n- career fit → mention role match and gap\n- what to learn → prioritize missing skills\n- course advice → connect to the missing skills\n- interview prep → mention likely questions and weak topics\n- roadmap → summarize week-wise next steps\n\nAlso include:\n1. A short direct answer\n2. Why this answer makes sense\n3. Next action steps""", system_instruction="""You are an expert AI Career Coach.\nUse the provided resume, skill gap, ATS, interview readiness, and job matching context.\nGive clear, practical, motivating advice.\nDo not invent experience or certifications.\nWhen possible, mention missing skills, next steps, learning priority, and interview preparation.\nKeep answers concise but useful.""", temperature=.5, max_output_tokens=1400)

    def career_reply_json(self, user_message: str, *, conversation_history: list[dict[str, str]] | None = None, **context_values: Any) -> dict[str, Any]:
        context = self.build_career_context(**context_values); history = "\n".join(f"{item.get('role', 'user').upper()}: {item.get('content', '')}" for item in (conversation_history or [])[-6:])
        return self._gemini.json(prompt=f"""CONTEXT:\n{context}\n\nCONVERSATION HISTORY:\n{history}\n\nUSER QUESTION:\n{user_message}\n\nReturn JSON with:\n{{\n  \"direct_answer\": \"\",\n  \"why_this_makes_sense\": \"\",\n  \"next_actions\": [\"\", \"\", \"\"],\n  \"recommended_skills\": [\"\", \"\", \"\"],\n  \"recommended_courses\": [\"\", \"\", \"\"],\n  \"interview_focus\": [\"\", \"\", \"\"]\n}}""", system_instruction="You are an AI Career Coach.\nReturn only valid JSON.", temperature=.2, max_output_tokens=1800)

    @staticmethod
    def build_learning_context(target_role: str, missing_skills: list[str] | None = None, learning_time_result: dict[str, Any] | None = None, roadmap: list[dict[str, Any]] | None = None, courses: list[dict[str, Any]] | None = None, interview_readiness: dict[str, Any] | None = None) -> str:
        context = [f"TARGET ROLE: {target_role}", ""]
        if missing_skills: context += ["MISSING SKILLS:", ", ".join(missing_skills), ""]
        if learning_time_result: context += ["LEARNING TIME ESTIMATE:", f"Raw Weeks: {learning_time_result.get('raw_total_weeks', '')}", f"Final Weeks: {learning_time_result.get('final_total_weeks', '')}", "", "SKILL-WISE LEARNING TIME:", "\n".join(str(row) for row in learning_time_result.get("skill_time", [])), ""]
        if roadmap: context += ["ROADMAP:", "\n".join(str(row) for row in roadmap), ""]
        if courses: context += ["COURSE RECOMMENDATIONS:", "\n".join(str(row) for row in courses), ""]
        if interview_readiness: context += ["INTERVIEW READINESS:", f"Final Score: {interview_readiness.get('final_interview_readiness_score', '')}", f"Level: {interview_readiness.get('level', '')}", ""]
        return "\n".join(context).strip()

    def learning_reply(self, user_message: str, target_role: str, *, missing_skills: list[str] | None = None, learning_time_result: dict[str, Any] | None = None, roadmap: list[dict[str, Any]] | None = None, courses: list[dict[str, Any]] | None = None, interview_readiness: dict[str, Any] | None = None, conversation_history: list[dict[str, str]] | None = None) -> str:
        context = self.build_learning_context(target_role, missing_skills, learning_time_result, roadmap, courses, interview_readiness); history = "\n".join(f"{item.get('role', 'user').upper()}: {item.get('content', '')}" for item in (conversation_history or [])[-6:])
        return self._gemini.text(prompt=f"""LEARNING CONTEXT:\n{context}\n\nCONVERSATION HISTORY:\n{history}\n\nUSER QUESTION:\n{user_message}\n\nAnswer in this format:\n1. Direct answer\n2. What to learn next\n3. A short learning plan\n4. Practice task\n5. One revision tip\n6. A motivating closing line""", system_instruction="""You are an AI Learning Assistant for ML, AI, Data Science, and Data Analytics students.\nYour job is to help the learner study smarter.\nGive practical study plans, concept explanations, practice tasks, quizzes, and weekly learning guidance.\nDo not make up achievements or certifications.\nKeep the response structured and friendly.""", temperature=.5, max_output_tokens=1500)

    def learning_reply_json(self, user_message: str, target_role: str, **kwargs: Any) -> dict[str, Any]:
        history = kwargs.pop("conversation_history", None)
        context = self.build_learning_context(target_role, **kwargs); history_text = "\n".join(f"{item.get('role', 'user').upper()}: {item.get('content', '')}" for item in (history or [])[-6:])
        return self._gemini.json(prompt=f"""LEARNING CONTEXT:\n{context}\n\nCONVERSATION HISTORY:\n{history_text}\n\nUSER QUESTION:\n{user_message}\n\nReturn JSON with:\n{{\n  \"direct_answer\": \"\",\n  \"next_topics\": [\"\", \"\", \"\"],\n  \"weekly_plan\": [\"\", \"\", \"\"],\n  \"practice_task\": \"\",\n  \"revision_tip\": \"\",\n  \"recommended_courses\": [\"\", \"\", \"\"],\n  \"motivation\": \"\"\n}}""", system_instruction="You are an AI Learning Assistant.\nReturn only valid JSON.", temperature=.2, max_output_tokens=1800)
