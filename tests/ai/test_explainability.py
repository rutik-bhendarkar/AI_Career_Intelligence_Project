from __future__ import annotations


def test_explainability_is_deterministic_without_llm(repository):
    from ai.explainability import ExplainabilityService
    report = ExplainabilityService(repository).explainability_module("Python, SQL", "Data Scientist")
    assert "error" not in report
    assert "gemini_explanation" not in report
    assert {"target_role", "overlap_percentage", "reason_text", "gap_text"} <= report.keys()
