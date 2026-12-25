from __future__ import annotations

import pytest


def test_resume_regex_helpers_do_not_need_file_parser():
    from ai.resume.parser import ResumeParser
    text = "Asha Doe\nasha@example.com\n+91-9876543210\nlinkedin.com/in/asha\ngithub.com/asha"
    assert ResumeParser.extract_email(text) == "asha@example.com"
    assert ResumeParser.extract_phone(text) == "+91-9876543210"
    assert ResumeParser._extract_url(text, "linkedin\\.com") == "linkedin.com/in/asha"


def test_resume_invalid_path(repository):
    from ai.common.errors import InvalidInputError
    from ai.resume import ResumeParser
    with pytest.raises(InvalidInputError):
        ResumeParser(repository).parse("missing_resume.txt")


def test_resume_parser_preserves_newlines_for_section_detection(repository, tmp_path):
    """The parser must keep newlines so extract_sections_from_text can split lines."""
    from ai.resume import ResumeParser
    resume = tmp_path / "resume.txt"
    resume.write_text(
        "Jane Doe\n"
        "jane@example.com\n"
        "Summary\n"
        "Data scientist with Python experience\n"
        "Skills\n"
        "Python, SQL, AWS, Machine Learning\n"
        "Projects\n"
        "Built a recommendation engine\n"
        "Education\n"
        "B.S. Computer Science\n",
        encoding="utf-8",
    )
    parsed = ResumeParser(repository).parse(str(resume))
    sections = parsed["sections"]
    assert "summary" in sections
    assert "skills" in sections
    assert "projects" in sections
    assert "education" in sections


def test_ats_analyzer_detects_sections_and_scores(repository):
    from ai.career_recommendation.artifacts import CareerArtifacts
    from ai.resume.analysis import ResumeAnalysisService
    service = ResumeAnalysisService(repository, CareerArtifacts(repository))
    resume_text = (
        "Jane Doe\n"
        "jane@example.com\n"
        "Summary\nData scientist with Python experience\n"
        "Skills\nPython, SQL, AWS, Machine Learning\n"
        "Projects\nBuilt a recommendation engine\n"
        "Education\nB.S. Computer Science\n"
    )
    result = service.ats_analyzer({"raw_text": resume_text, "sections": {}}, "Data Scientist")
    assert result["section_score"] > 0
    assert "summary" in result["present_sections"]
    assert "skills" in result["present_sections"]
    assert "education" in result["present_sections"]


def test_resume_text_and_sections_returns_raw_uncleaned():
    from ai.resume.analysis import ResumeAnalysisService
    raw = "Header\nSkills\nPython, SQL\nEducation\nB.S.\n"
    text, sections = ResumeAnalysisService._resume_text_and_sections({"raw_text": raw, "sections": {}})
    assert "\n" in text  # newlines preserved for section detection
    assert "skills" in sections
    assert "education" in sections


def test_interview_questions_readiness_and_evaluation(repository):
    from types import SimpleNamespace
    from ai.common.errors import InvalidInputError
    from ai.interview import InterviewService
    from ai.skill_gap import SkillGapService
    service = InterviewService(repository, SkillGapService(repository))
    pack = service.build_interview_pack("Data Scientist", "Python, SQL")
    assert len(pack["questions"]) == 25
    report = service.interview_readiness_score("Python SQL", "Data Scientist", "Python, SQL")
    assert report["level"] in {"Excellent", "Strong", "Moderate", "Needs Improvement", "Weak"}
    question = SimpleNamespace(question_text="Explain SQL joins", reference_answer="Explain joins and filtering", expected_skills=["SQL"])
    result = service.evaluate_answer("SQL joins combine tables. For example, an inner join returns matching rows.", question)
    assert result["evaluation_method"] == "deterministic_rubric"
    assert 0 <= result["score"] <= 100
    assert result["feedback"] and result["improvements"]
    with pytest.raises(InvalidInputError):
        service.evaluate_answer(" ", question)
