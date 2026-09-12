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


def test_interview_questions_readiness_and_unimplemented_evaluation(repository):
    from ai.interview import InterviewService
    from ai.skill_gap import SkillGapService
    service = InterviewService(repository, SkillGapService(repository))
    pack = service.build_interview_pack("Data Scientist", "Python, SQL")
    assert len(pack["questions"]) == 25
    report = service.interview_readiness_score("Python SQL", "Data Scientist", "Python, SQL")
    assert report["level"] in {"Excellent", "Strong", "Moderate", "Needs Improvement", "Weak"}
    with pytest.raises(NotImplementedError):
        service.evaluate_answer("answer")
