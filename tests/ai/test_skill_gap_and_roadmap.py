from __future__ import annotations


def test_skill_gap_and_readiness_have_recovered_shape(repository):
    from ai.skill_gap import SkillGapService
    service = SkillGapService(repository)
    result = service.analyze("Data Scientist", "Python, SQL, Pandas")
    assert "error" not in result
    assert {"target_role", "matched_skills", "missing_skills", "readiness_score", "priority_missing_skills"} <= result.keys()
    readiness = service.calculate_readiness("Data Scientist", "Python, SQL, Pandas, Tableau")
    assert readiness["final_readiness_score"] >= readiness["base_readiness_score"]


def test_unknown_skill_gap_role_returns_notebook_error(repository):
    from ai.skill_gap import SkillGapService
    assert "error" in SkillGapService(repository).analyze("Not A Real Role", "Python")


def test_roadmap_and_learning_time(repository):
    from ai.roadmap import RoadmapService
    service = RoadmapService(repository)
    roadmap = service.generate_roadmap("Data Scientist", "Python, SQL")
    assert roadmap[0]["phase"] == "Foundation"
    estimate = service.learning_time_estimator("Data Scientist", "Python, SQL")
    assert "error" not in estimate
    assert estimate["final_total_days"] == estimate["final_total_weeks"] * 7
