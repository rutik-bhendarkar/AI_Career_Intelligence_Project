"""Hybrid score invariants and representative profile comparisons."""
import os
import pytest


@pytest.fixture(scope='module')
def matcher():
    if not os.getenv('CAREER_ONNX_DIR'):
        pytest.skip('requires the real offline ONNX model')
    from ai.career_recommendation.hybrid import HybridCareerMatcher
    from ai.career_recommendation.artifacts import CareerArtifacts
    from ai.common.config import AISettings
    from ai.common.data import CareerDataRepository
    settings = AISettings.from_environment()
    return HybridCareerMatcher(CareerDataRepository(settings), CareerArtifacts(settings))


@pytest.mark.parametrize('text,years,expected', [
    ('Skills: Python, machine learning, scikit-learn, statistics.\nProjects:\nBuilt machine learning models using Python and scikit-learn and statistics.', 0, ('ML Intern', 'Data Science Intern', 'Data Scientist')),
    ('Skills: Python SQL pandas statistics scikit-learn.\nProjects:\nBuilt Python SQL pandas statistics scikit-learn data science models.', 0, ('Data Scientist', 'Data Science Intern')),
    ('Skills: SQL Python Excel Power BI Tableau.\nProjects:\nBuilt SQL Python Excel Power BI Tableau dashboards.', 1, ('Data Analyst', 'Data Analytics Intern', 'Business Intelligence Analyst')),
    ('Skills: SQL Excel Power BI communication documentation.\nProjects:\nBuilt SQL Excel Power BI dashboards and documentation for stakeholder communication.', 1, ('Business Analyst',)),
    ('Skills: Python Docker Kubernetes MLflow AWS machine learning.\nProjects:\nDeployed machine learning models using Python Docker Kubernetes MLflow and AWS.', 7, ('MLOps Engineer', 'Machine Learning Engineer')),
])
def test_representative_profiles(matcher, text, years, expected):
    result = matcher.match(text, years)
    assert result['evidence_status'] == 'available'
    roles = [r['role'] for r in result['predictions']]
    assert any(role in roles for role in expected), roles
    assert all(0 <= row['score'] <= 100 for row in result['predictions'])
    assert result == matcher.match(text, years)
    print('profile', expected[0], [(row['role'], row['score']) for row in result['predictions']])


def test_insufficient_title_only_and_unknown_skills(matcher):
    for text in ('', 'photographer carpenter painter', 'Machine Learning Engineer ' * 20, 'Skills: unsupported fictionalframework'):
        assert matcher.match(text, 0)['evidence_status'] == 'insufficient'


def test_negation_critical_and_long_resume(matcher):
    result = matcher.match('Skills: Python SQL. I have no experience with Kubernetes.\nProjects:\n' + ('Built Python SQL project.\n' * 100), 0)
    assert result['predictions']
    assert all(row['score'] <= 79 for row in result['predictions'] if row['critical_missing_skills'])
    assert all('kubernetes' not in row['matched_skills'] for row in result['predictions'])


def test_aliases_deduplicate_and_reject_negated_list(matcher):
    skills, _, _, _ = matcher._extract('Skills: sklearn, scikit-learn, Postgres, ML, NLP, PowerBI. No Docker or Kubernetes.')
    assert {'scikit-learn', 'postgresql', 'machine learning', 'natural language processing', 'power bi'} <= skills
    assert 'docker' not in skills and 'kubernetes' not in skills


def test_explanations_do_not_echo_contact_details(matcher):
    text = 'Skills: Python SQL pandas statistics scikit-learn.\nProjects:\nBuilt Python SQL pandas statistics scikit-learn models; contact person@example.com https://example.com +1 555 123 4567.'
    result = matcher.match(text, 1)
    evidence = str(result['predictions'])
    assert 'person@example.com' not in evidence and 'https://example.com' not in evidence and '555 123 4567' not in evidence
    for row in result['predictions']:
        assert set(row['demonstrated_skills']) <= set(row['matched_skills'])


def test_skills_list_is_not_treated_as_project_evidence(matcher):
    skills, demonstrated, _, _ = matcher._extract('Skills: Python SQL pandas. Projects: Built a website using HTML.')
    assert {'python', 'sql', 'pandas'} <= skills
    assert not ({'python', 'sql', 'pandas'} & demonstrated)
