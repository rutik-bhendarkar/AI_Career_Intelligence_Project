"""Real-artifact inference checks for the production container."""
import math
import time
from importlib.metadata import PackageNotFoundError, version
import numpy as np
from ai.common.config import AISettings
from ai.common.data import CareerDataRepository
from ai.career_recommendation.artifacts import CareerArtifacts
from ai.career_recommendation.service import CareerRecommendationService
from ai.salary_prediction.service import SalaryPredictionService

settings = AISettings.from_environment()
artifacts = CareerArtifacts(settings)
service = CareerRecommendationService(artifacts, CareerDataRepository(settings))
text = "Python, SQL, Pandas, NumPy, Scikit-learn, Machine Learning, TensorFlow and Statistics"
start = time.perf_counter()
import tensorflow as tf
def installed(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return "not installed"

print("versions", {name: installed(name) for name in ("tensorflow-cpu", "tensorflow", "keras", "transformers", "torch", "sentence-transformers")}, flush=True)
classifier = artifacts.load_classifier()
assert classifier.input_shape[-1] == 386 and classifier.output_shape[-1] == 40
from sentence_transformers import SentenceTransformer
assert SentenceTransformer is not None
embedding = artifacts.load_sentence_transformer().encode([text])
assert embedding.shape == (1, 384) and np.isfinite(embedding).all()
vector = service.build_user_vector(text, 0, 6)
assert vector.shape == (1, 386) and np.isfinite(vector).all()
print("framework and model initialization seconds", round(time.perf_counter() - start, 3), "tensorflow", tf.__version__, flush=True)
for label in ("first_prediction_after_load", "warm"):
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
