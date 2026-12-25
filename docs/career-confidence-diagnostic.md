# Career model confidence diagnostic

The real local test with the skills Python, SQL, Pandas, NumPy, scikit-learn,
machine learning, TensorFlow and statistics, zero years and 6 LPA produced
Data Quality Analyst 2.67%, Data Science Intern 2.63%, and ML Intern 2.63%.
The observed entropy was 3.6884, close to ln(40), about 3.6889. These are
model class probabilities, not a suitability or hiring probability.

The recovered notebook constructs training text from primary skills, secondary
skills, tools and profile text. The latter contains the target role explicitly,
which can leak the label. Inference accepts arbitrary free-form input, so a
short skill list differs substantially from the training text. The notebook
uses all-MiniLM-L6-v2 and concatenates its 384 embeddings with scaled experience
and salary; the service preserves this ordering and resolves labels using the
saved encoder. The exact provenance of the scaler and training split is not
independently established. The scaler maps (0 years, 6 LPA) to approximately
(-1.941, -0.00047), outside the training interval for the first feature. The
notebook includes earlier preprocessing before fitting its scaler, so double
scaling or a unit mismatch is plausible and requires provenance verification.

The service divides model outputs by their sum. This does not turn flat
probabilities into meaningful confidence. A single profile cannot distinguish
preprocessing mismatch from poor model quality or corrupted/incompatible
artifacts. Compare raw outputs, representative profiles and raw/processed
training data against a trusted independent held-out set before changing
preprocessing or deploying calibration. Do not include target-role labels in
evaluation input. No retraining or weights were changed.
