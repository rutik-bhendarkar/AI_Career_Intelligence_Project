"""Real-artifact inference checks for the production container."""
import math
import time
from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from ai.career_recommendation.artifacts import CareerArtifacts
from ai.career_recommendation.service import CareerRecommendationService
from ai.salary_prediction.service import SalaryPredictionService

settings = AISettings.from_environment()
artifacts = CareerArtifacts(settings)
service = CareerRecommendationService(artifacts, CareerDataRepository(settings))
text = "Python, SQL, Pandas, NumPy, Scikit-learn, Machine Learning, TensorFlow and Statistics"
for label in ("cold", "warm"):
    start = time.perf_counter()
    result = service.predict_role_confidence(text, 0, 6, 3)
    assert len(result["all_probabilities"]) == 40
    assert all(math.isfinite(x) for x in result["all_probabilities"])
    assert len(result["predictions"]) == 3
    print(label, "seconds", round(time.perf_counter() - start, 3), "top", result["top_role"], flush=True)
salary = SalaryPredictionService(settings).predict_salary(work_year=2022, experience_level="SE", employment_type="FT", job_title="Data Scientist", employee_residence="US", remote_ratio=100, company_location="US", company_size="M")
assert salary["currency"] == "USD" and salary["predicted_salary_usd"] > 0
print("salary model USD inference passed", flush=True)
try:
    import resource
    print("peak_rss_kib", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)
except ImportError:
    pass
