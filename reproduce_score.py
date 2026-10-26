"""Reproduce the existing ATS score for the example resume."""
from __future__ import annotations

import csv

from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from ai.resume.analysis import ResumeAnalysisService


def main() -> None:
    settings = AISettings.from_environment()
    repo = CareerDataRepository(settings)
    service = ResumeAnalysisService(repo, None, None)

    with open("datasets/parsed_resume.csv", newline="", encoding="utf-8") as f:
        row = next(csv.DictReader(f))

    print("COLUMNS:", list(row.keys()))
    print("text_length:", row["text_length"])
    print("skills:", row["skills"])
    print("education:", row["education"][:300])

    # The parsed_resume.csv embeds full raw text inside the education column.
    raw_text = row["education"]
    resume_input = {
        "raw_text": raw_text,
        "sections": {},
        "email": row["email"],
        "phone": row["phone"],
        "linkedin": row["linkedin"],
        "github": row["github"],
    }

    result = service.ats_analyzer(resume_input, "Machine Learning Engineer", job_description=None)
    print("\n=== ATS ANALYZER RESULT (no JD, CSV data) ===")
    for k, v in result.items():
        print(f"{k}: {v}")

    # --- Verify section detection with newline-preserved resume ---
    print("\n=== ATS ANALYZER RESULT (newline-preserved resume) ===")
    multi_line_resume = (
        "Rutik Bhendarkar\n"
        "rutikbhendarkar07@gmail.com | +91-7066335168\n"
        "linkedin.com/in/rutik-bhendarkar | github.com/rutik-bhendarkar\n"
        "Summary\n"
        "Data science student with hands-on experience in machine learning, Python, "
        "and statistical analysis.\n"
        "Skills\n"
        "Python, SQL, Pandas, NumPy, Scikit-learn, TensorFlow, AWS, Docker, Flask, "
        "Tableau, Power BI, Statistics, Machine Learning\n"
        "Education\n"
        "B.E. Electronics and Telecommunication, 2022\n"
        "Projects\n"
        "Built an end-to-end ML pipeline for churn prediction using Python and XGBoost.\n"
        "Developed a sales dashboard using Power BI and SQL.\n"
        "Experience\n"
        "Data Science Intern at TechCorp (Jun 2021 - Aug 2021)\n"
        "Certifications\n"
        "Google Machine Learning Crash Course, Coursera Deep Learning Specialization\n"
    )
    result2 = service.ats_analyzer({"raw_text": multi_line_resume, "sections": {}}, "Machine Learning Engineer")
    print(f"section_score: {result2['section_score']}")
    print(f"present_sections: {result2['present_sections']}")
    print(f"missing_sections: {result2['missing_sections']}")
    print(f"bullet_count: {result2.get('bullet_count', 0)}")

    # Breakdown
    role_map = service._role_skill_map()
    aliases = service._alias_map()
    role = service._role_skill_map() and __import__("ai.common.text", fromlist=["normalize_skill"]).normalize_skill("Machine Learning Engineer")
    print("\n=== ROLE SKILL MAP (ML Engineer) ===")
    print(role_map.get(role, {}))
    print("total weight:", sum(role_map.get(role, {}).values()))

    if result2["section_score"] > 0 and len(result2["present_sections"]) >= 4:
        print("\n✅ Section detection working correctly with newline-preserved resume")
    else:
        print("\n❌ Section detection is not working as expected")


if __name__ == "__main__":
    main()