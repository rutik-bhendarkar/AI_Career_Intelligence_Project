# Colab-to-Production Map

## Audit scope and historical context

**Audit date:** 2026-09-09  
**Audit mode:** read-only inspection before this document was created.

This document began as a planning artifact before the recovered implementation was restored. The current implementation is now present under `ai/`, `backend/`, `frontend/`, and `tests/`; the files listed below are the current source of truth for runtime behavior. Historical planning notes in later sections remain useful for provenance, but must not be read as an inventory of the current filesystem.

### Source-of-truth status

The recovered Colab-compatible implementation is available in `notebooks/ai_career_intelligence_system.py` and is adapted into the runtime modules under `ai/`. The current project preserves the trained artifacts in `models/`, reference/generated data in `datasets/`, persistence in `backend/app/models/`, and user-facing integration in `frontend/`. Some capabilities remain intentionally unavailable when their source artifact or algorithm is absent: salary inference requires `salary_predictor_xgb.pkl`, and interview answer evaluation is not implemented in the recovered source.

The mapping below distinguishes two evidence levels:

- **Artifact-backed:** behavior is evidenced by a model artifact, dataset schema, or a generated report present in this workspace.
- **Unverified:** a requested feature has no recovered implementation available for inspection. Do not implement or substitute an algorithm until the Colab source is available.

Generated CSV/JSON reports are examples of prior runs, not a substitute for the source code that produced them.

## Inventory audited

| Location | Findings | Status |
| --- | --- | --- |
| `notebooks/` | `ai_career_intelligence_system.py` contains the recovered source implementation. | Source reference; do not retrain at runtime |
| `models/` | Five artifacts; one Keras model, three serialized preprocessing artifacts, and one SBERT model identifier. | Preserve unchanged |
| `datasets/` | 20 CSV files: source/cleaned/processed datasets plus prior run outputs. | Preserve; classify before runtime use |
| `reports/` | `parsed_resume.json`, `explainability_report.json`; both contain generated, user-derived content. | Sensitive generated output |
| `ai/`, `backend/`, `database/`, `frontend/`, `tests/` | Current application, persistence, UI, and regression-test implementation. | Active runtime/test code |
| Project root | Dependency manifests and environment examples; no Git repository metadata was available at this root during the audit. | Keep secrets in ignored `.env` files |

## Feature map

| Feature | Colab implementation | Input | Output | Model/artifact | Dataset | Dependencies | AI module | Backend API candidate | Database persistence |
| ------- | -------------------- | ----- | ------ | -------------- | ------- | ------------ | --------- | --------------------- | -------------------- |
| Career prediction | **Unverified; artifact-backed classifier exists.** Exact feature assembly and post-processing require recovered Colab code. | Profile/resume-derived text and any structured fields used by Colab. | Predicted role and class probabilities/ranking, if exposed by Colab. | `career_model.keras`, `tfidf_vectorizer.pkl`, `scaler.pkl`, `label_encoder.pkl` | `career_roles_clean.csv`, `career_roles_processed.csv` | TensorFlow/Keras 3, scikit-learn, joblib, NumPy; exact versions unverified | `ai/career_prediction/` | `POST /v1/career/predict` | Prediction run, input snapshot reference, role scores, model version |
| Skill analysis / normalization | **Unverified; artifact-backed vocabulary.** `skills_clean.csv` appears to be the canonical skill catalog. | Resume/profile text or explicit skills. | Canonical skills, aliases, category, sub-category, level. | No trained model evidenced. | `skills_clean.csv` | pandas; exact extraction library unverified | `ai/skills/` | `POST /v1/skills/analyze` | Extracted skills and user-confirmed skills |
| Skill-gap analysis | **Artifact-backed output; formula unverified.** `skill_gap_report.csv` shows role, score, matched and missing skills. | Current normalized skills; target role. | Readiness score, matched skills, missing skills. | Possibly TF-IDF/SBERT; not provable without Colab. | `skills_clean.csv`, `career_roles_*.csv`, `skill_gap_report.csv` | pandas; semantic-model dependency is unverified | `ai/skill_gap/` | `POST /v1/roles/{role}/skill-gap` | Target role, analysis run, matched/missing skills |
| Readiness scoring | **Artifact-backed output; formula unverified.** | Current skills; target role. | Base readiness, final readiness, matched/missing/extra skills. | No distinct artifact evidenced. | `readiness_report.csv`, `skill_gap_report.csv` | pandas; exact dependencies unverified | `ai/readiness/` | `POST /v1/roles/{role}/readiness` | Score history, component scores, role version |
| Salary prediction / benchmarking | **Dataset-backed; predictive model not evidenced.** Existing salary data is historical compensation data. | Job/role, experience, location, work mode and any Colab fields. | Salary estimate/range and currency/unit, if Colab supplies one. | `scaler.pkl` may be related but cannot be attributed safely. | `salary_clean.csv`, `salary_processed.csv`, `jobs_clean.csv`, `jobs_processed.csv`, `career_path.csv` | pandas, scikit-learn, NumPy; exact model unverified | `ai/salary/` | `POST /v1/salary/estimate` | Estimate runs, assumptions, source dataset version |
| Course recommendation | **Artifact-backed output; ranking algorithm unverified.** Output includes semantic similarity and final score. | Missing skills, target role, learner preference fields if used. | Ranked courses with organization, type, rating, difficulty, enrollment, semantic similarity, final score. | `sbert_model.txt` identifies `all-MiniLM-L6-v2`; whether it is used here must be confirmed. | `courses_clean.csv`, `course_recommendations.csv` | sentence-transformers and PyTorch are likely only if confirmed by Colab | `ai/recommendations/courses/` | `POST /v1/courses/recommendations` | Recommendation run, course IDs/metadata snapshot, user saves/completions |
| Roadmap generation | **Artifact-backed failure output; implementation unverified.** Existing run returned `Role 'ml engineer' not found in role_skill_map.` | Target role and skill gaps. | Ordered roadmap, milestones, or validation error. | No artifact evidenced. | `ml_engineer_roadmap.csv`, likely `skills_clean.csv` | pandas; exact dependencies unverified | `ai/roadmap/` | `POST /v1/roadmaps/generate` | Roadmap, steps, target role, completion state |
| Learning-time estimation | **Artifact-backed output; formula unverified.** | Target role, missing skills. | Skill category/level, estimated weeks/days, importance, description, practice task. | No model evidenced. | `ml_engineer_learning_time.csv`, `skills_clean.csv` | pandas; exact dependencies unverified | `ai/roadmap/learning_time.py` | `POST /v1/roadmaps/learning-time` | Learning estimates and user progress |
| Resume parsing | **Artifact-backed output; parser implementation unverified.** | Uploaded resume (PDF/DOCX/text). | Filename, contact fields, education, experience, skills, raw text, sections, text length. | No model evidenced. | `parsed_resume.csv`, `reports/parsed_resume.json` | PDF/DOCX parsing package cannot be confirmed; text/regex processing likely but unverified | `ai/resume/parser/` | `POST /v1/resumes/parse` | Original file object reference, parsed fields, raw-text retention policy, parser version |
| Resume analysis / tailoring | **Artifact-backed output; algorithm unverified.** `explainability_report.csv` contains a resume rationale and tailored summary. | Parsed resume/profile and target role. | Role-focused rationale, matched/missing skills, tailored summary. | Possibly career classifier plus semantic matching; not provable. | `explainability_report.csv`, `career_roles_*.csv`, `skills_clean.csv` | Exact dependencies unverified | `ai/resume/analysis/` | `POST /v1/resumes/{id}/analyze` | Analysis run, suggestions, optional tailored resume version |
| ATS analysis | **Artifact-backed output; scoring formula unverified.** | Parsed resume, target role, possibly job description. | Overall ATS score/grade; keyword/section/project/certification/format/JD components; suggestions. | No model evidenced. | `ml_engineer_ats_report.csv`, `skills_clean.csv` | pandas; exact parser/NLP dependencies unverified | `ai/ats/` | `POST /v1/resumes/{id}/ats` | ATS run, component scores, matched/missing terms, suggestions |
| Job-description matching | **Artifact-backed output; formula unverified.** Output includes semantic, keyword, section, role-fit, final scores. | Parsed resume plus JD text and optional target role. | Match scores, matched/missing keywords/sections, suggestions. | SBERT identifier is a candidate semantic encoder, but usage is unverified. | `jd_match_report.csv`, `skills_clean.csv`, `career_roles_*.csv` | sentence-transformers/PyTorch only if recovered code confirms it | `ai/jd_matching/` | `POST /v1/resumes/{id}/match-jd` | JD text/hash, match run, scores, gap/suggestions |
| Interview preparation | **Artifact-backed output; question generation logic unverified.** | Target role; skills/gaps; difficulty or topic if accepted by Colab. | Question, category, difficulty, topic, expected answer hint. | No model evidenced. | `ml_engineer_questions.csv` | Exact dependencies unverified | `ai/interview/preparation/` | `POST /v1/interviews/questions` | Question sets, user attempts, chosen role/topic |
| Interview readiness / evaluation | **Readiness output is artifact-backed; answer-evaluation behavior is not evidenced.** | For readiness: role, resume/skills/JD inputs. For answer evaluation: no source/output evidence. | Readiness score/level/components and suggestions; answer-level evaluation is **unverified**. | No model evidenced. | `ml_engineer_interview_readiness.csv` | Exact dependencies unverified | `ai/interview/readiness/` | `POST /v1/interviews/readiness`; reserve `/evaluate` until source confirms it | Readiness runs; evaluation attempts only after source verification |
| Explainability | **Artifact-backed output; algorithm/prompt unverified.** JSON includes overlap, skills, rationale/gap text, and a `gemini_explanation` field. | Target role and profile/skill comparison inputs. | Scores/overlap, matched/missing/extra skills, rationale/gap text, optional generated explanation. | Possible career classifier, TF-IDF, and/or SBERT; Gemini use cannot be confirmed from output alone. | `reports/explainability_report.json`, `explainability_report.csv` | LLM SDK/API is conditional pending Colab inspection | `ai/explainability/` | `POST /v1/career/explain` | Explanation run, deterministic component data, model/prompt version |
| Career mentor | **No recovered implementation.** A generated Gemini-labelled explanation alone is insufficient to establish a mentor feature. | Unverified. | Unverified. | None evidenced. | None evidenced. | LLM provider/SDK unverified | Reserve `ai/mentor/` only after source confirmation | Reserve `POST /v1/mentor/messages` | Conversation/session/message retention only after confirmed scope and consent |

## A. Trained model artifacts

| Artifact | Observed metadata / use | Production treatment |
| --- | --- | --- |
| `models/career_model.keras` | Valid Keras 3.13.2 sequential model. Input shape is 386; output is a 40-unit softmax. Layers: Dense 512/256/128/64 with ReLU, dropout 0.3 after the first two dense layers, then 40-class softmax. Saved 2026-09-09. This establishes a career-classification model, not its exact input pipeline. | Load read-only at application startup through one model registry; never retrain, overwrite, or load per request. |
| `models/label_encoder.pkl` | Joblib/pickle serialization identifies `sklearn.preprocessing.LabelEncoder`; static inspection shows a 40-element `classes_` array. | Load with the classifier so predicted class indices decode consistently. Deserialize only trusted, release-controlled files. |
| `models/tfidf_vectorizer.pkl` | Named TF-IDF preprocessing artifact. Its vocabulary/config could not be safely/fully inspected from the joblib stream without deserializing it. | Load with the career prediction pipeline only if Colab confirms it supplies the classifier's text features. |
| `models/scaler.pkl` | Joblib/pickle serialization identifies `sklearn.preprocessing.MinMaxScaler`; static metadata shows a two-element feature-name array. Exact columns must come from Colab. | Load with the corresponding numerical preprocessing path; do not infer feature order. |
| `models/sbert_model.txt` | Text value: `all-MiniLM-L6-v2`. It is a model identifier, not the model weights. | At startup, optionally load/cache this Sentence-BERT model only after recovered code confirms feature use. Pin model revision/cache policy. |

## B. Preprocessing artifacts

- `tfidf_vectorizer.pkl`: serialized text vectorizer; preserve its tokenization, vocabulary, IDF, and output dimensions exactly.
- `scaler.pkl`: serialized `MinMaxScaler`; apply only to the exact two named columns and in the exact Colab feature order.
- `label_encoder.pkl`: serialized role-label mapping; use to decode the 40 classifier outputs.
- `sbert_model.txt`: configuration pointer to the external Sentence-BERT model `all-MiniLM-L6-v2`; the actual Hugging Face/Sentence Transformers cache is absent from the project.
- `career_roles_processed.csv`, `jobs_processed.csv`, and `salary_processed.csv`: processed data snapshots, not model artifacts. Their transformations must not be reverse-engineered as replacements for notebook preprocessing.

## C. Datasets and purpose

| Dataset(s) | Rows | Apparent purpose | Classification |
| --- | ---: | --- | --- |
| `career_roles_clean.csv`, `career_roles_processed.csv` | 10,000 each | Career-role profiles with text, skills, seniority, education, location, work mode, and salary. Strong candidate training/source data for career prediction. | Training/reference; preserve immutably |
| `skills_clean.csv` | 234 | Canonical skill catalog with aliases, category, level, description, and source. | Static reference resource |
| `courses_clean.csv` | 891 | Course catalog with provider, type, rating, difficulty, and enrollment. | Static reference resource |
| `jobs_clean.csv`, `jobs_processed.csv` | 20,000 each | Job-market/salary records, including salary in USD, geography, seniority, and work mode. | Training/reference; preserve immutably |
| `salary_clean.csv`, `salary_processed.csv` | 607 each | Smaller salary dataset and transformed snapshot. | Training/reference; preserve immutably |
| `career_path.csv` | 5 | Example role/seniority/experience/salary path rows. | Static/reference; confirm role before runtime use |
| `parsed_resume.csv`, `explainability_report.csv`, `jd_match_report.csv`, `readiness_report.csv`, `skill_gap_report.csv` | 1 each | Prior generated run outputs. | Generated examples; do not use as training input |
| `course_recommendations.csv` | 5 | Prior course-ranking output. | Generated example |
| `ml_engineer_ats_report.csv`, `ml_engineer_interview_readiness.csv` | 1 each | Prior ATS and interview-readiness outputs. | Generated examples |
| `ml_engineer_questions.csv` | 25 | Prior interview-question output. | Generated example / seed only after Colab confirms use |
| `ml_engineer_learning_time.csv` | 108 | Prior learning-time-plan output. | Generated example |
| `ml_engineer_roadmap.csv` | 1 | Failure output, not a valid roadmap; error says `Role 'ml engineer' not found in role_skill_map.` | Generated error evidence |

## D. Important functions/classes from Colab

None can be listed truthfully: the recovered Colab implementation is not present in `notebooks/` at audit time. When it is supplied, inventory every function/class with:

1. Exact name and notebook/cell location.
2. Inputs, return schema, side effects, model/dataset dependencies, and exception behavior.
3. Preprocessing order, constants, scoring weights, thresholds, prompts, and role-name normalization.
4. External calls and credentials.
5. Test fixtures created from representative notebook inputs/outputs before moving code into `ai/`.

## E. Colab-only conversion inventory

No Colab source was available to search, so none of the following can be marked present or absent. Inspect the recovered notebook for each item and replace it through configuration/adapters without changing AI behavior:

| Colab-only pattern | Production conversion |
| --- | --- |
| Google Drive paths (`/content/drive/...`) | Resolve from a configured project/resource root, never from user-controlled paths. |
| `/content/...` paths | Use `pathlib.Path` and application settings. |
| `get_ipython()` | Remove; invoke standard Python functions/CLI tasks. |
| `!pip`, `!apt` | Move to pinned dependency files and deployment image build; never run at request time. |
| Streamlit UI code | Separate from AI services; frontend is intentionally out of scope now. |
| Notebook display code (`display`, `Markdown`, plots/widgets) | Return typed JSON/domain objects; render only at the presentation layer later. |
| Hardcoded local paths | Replace with settings validated at startup. |
| Hardcoded credentials/API keys | Move to environment/secret manager; rotate any discovered secrets immediately. |
| Demo-only cells / fixed resume, JD, or role | Convert to tests/fixtures outside production runtime and avoid shipping personal data. |

## F. Required Python dependencies

### Confirmed minimum for the inspected artifacts

- Python (version must be pinned after Colab inspection; Python 3.14 is present locally but compatibility is unverified)
- `tensorflow` / `keras` (artifact metadata: Keras 3.13.2)
- `scikit-learn` (for `LabelEncoder`, `MinMaxScaler`, TF-IDF artifact)
- `joblib`
- `numpy`
- `pandas` (CSV/reference-data handling)

### Conditional; add only when the recovered Colab code confirms use

- `sentence-transformers`, `torch`, and a pinned model revision for `all-MiniLM-L6-v2`
- A PDF/DOCX extractor such as `pymupdf`, `pdfplumber`, or `python-docx`
- An LLM provider SDK (the report field is named `gemini_explanation`, but no implementation was available to confirm the client)
- Web/API dependencies such as `fastapi`, `uvicorn`, `pydantic`, `sqlalchemy`, `alembic`, `pymysql` or `mysqlclient`
- Test/quality tools such as `pytest`, `pytest-cov`, `ruff`, and `mypy`

Do not create a lockfile until the recovered notebook is available to establish compatible TensorFlow, scikit-learn, joblib, NumPy, and Sentence Transformers versions.

## G. Required environment variables

No variable names can be confirmed from absent Colab code. The following production configuration is proposed; it must not change AI behavior and must use a `.env.example` later, never real secrets.

| Variable | Required when | Purpose |
| --- | --- | --- |
| `APP_ENV` | Always | Environment selector (`development`, `test`, `production`). |
| `MODEL_DIR` | Always | Read-only directory containing preserved model artifacts. |
| `DATASET_DIR` | Always | Read-only reference/training dataset location. |
| `REPORTS_DIR` | If on-disk generated reports are retained | Generated-report storage location, outside source control in production. |
| `UPLOADS_DIR` or object-storage settings | Resume upload feature | Private temporary upload/object location. |
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | Database-backed deployment | MySQL connection configuration. |
| `MYSQL_SSL_CA` / `MYSQL_SSL_MODE` | TLS-enabled MySQL | Database transport security. |
| `LLM_API_KEY` (provider-specific name after source inspection) | Only if Colab actually calls an LLM | Server-side API credential; do not expose to clients. |
| `SENTENCE_TRANSFORMERS_HOME` / `HF_HOME` | If SBERT is used | Controlled cache location for downloaded model weights. |
| `MAX_UPLOAD_BYTES` | Resume uploads | Enforced upload size limit. |
| `CORS_ALLOWED_ORIGINS` | API deployment | Explicit browser-origin allowlist. |
| `LOG_LEVEL` | Always | Logging level; logs must not include raw resumes or secrets. |

## H. MySQL persistence

Persist user state and reproducible analysis metadata, not immutable model/dataset files.

| Domain | Store |
| --- | --- |
| Identity and consent | User, consent/version, retention preferences. |
| Resumes | Private file-object reference, checksum, parser version, parsed structured fields, extraction status. Store raw text only with explicit retention/consent and encryption. |
| Profiles and skills | User-confirmed profile fields and normalized skills; preserve source (`parsed` vs `user_confirmed`). |
| Analyses | Career predictions, score breakdowns, model/artifact versions, target role, timestamps, inputs represented by immutable references/hashes. |
| Job descriptions | User-provided JD text/hash, source metadata, retention/consent, match results. |
| Recommendations and roadmaps | Generated course/roadmap snapshots, completion/progress state, algorithm/data version. |
| Interview workflows | Question sets, attempts, readiness results; store answer text only with consent and retention limits. |
| Audit/operations | Request correlation IDs, model/data versions, status/error codes; exclude PII/raw document content. |

Never store API keys, model binaries, bulk CSV training data, or external model caches in MySQL.

## I. Static application resources

- Preserved artifacts under `models/` (read-only; version/checksum tracked).
- Curated reference data: `skills_clean.csv`, `courses_clean.csv`, `career_path.csv` after source confirmation.
- Immutable training/reference snapshots: `career_roles_*.csv`, `jobs_*.csv`, `salary_*.csv` (not request-time mutable data).
- Versioned role taxonomy, scoring constants, and prompt templates only after extraction verbatim from Colab.
- Generated reports and user resumes are **not** static resources; they belong in private, retention-controlled storage.

## J. Startup-loading plan

Load once per worker/process through a read-only model registry, health-check compatibility, and expose versions/checksums in internal diagnostics:

1. `career_model.keras`
2. `label_encoder.pkl`
3. `tfidf_vectorizer.pkl` only together with its recovered feature-assembly logic
4. `scaler.pkl` only together with the recovered two-column order
5. `skills_clean.csv` and other small approved reference catalogs
6. Sentence-BERT `all-MiniLM-L6-v2` only if the recovered Colab code proves it is needed at request time; cache it and avoid duplicate worker downloads.

Do not load large training datasets per request. Do not deserialize pickle/joblib files from uploads or paths supplied by users.

## K. Potential security problems

- **Confirmed sensitive data:** `reports/parsed_resume.json` and `datasets/parsed_resume.csv` contain a person's resume text, email, phone number, and social profiles. Treat them as confidential; remove from any public repository/release through a separately approved change and rotate/redact as appropriate.
- Generated outputs may contain PII and, if an LLM is used, user data may leave the system. Obtain consent, minimize content, document the processor, and provide retention/deletion controls.
- Pickle/joblib deserialization can execute code. Only load hashes/version-controlled artifacts from the trusted model directory at startup; never accept serialized artifacts from users.
- Resume/JD uploads need MIME/signature verification, size/page limits, malware scanning, encrypted private storage, authorization checks, and deletion workflows.
- Never hardcode database credentials or LLM keys. Use server-side secrets and redact logs/errors.
- LLM-based features require prompt-injection resistance, output validation, request rate limits, cost limits, and separation of untrusted resume/JD text from system instructions.
- Career and salary outputs are sensitive recommendations: disclose limitations, version analyses, and avoid using protected attributes for decisions unless explicitly justified, lawful, and tested.

## L. Potential performance problems

- Loading TensorFlow/Keras or Sentence-BERT per request would create severe latency and memory pressure; use per-worker startup initialization and bounded worker concurrency.
- Sentence-BERT inference and LLM calls need batching/caching/timeouts only if their recovered code uses them; cache by content hash and model version.
- Resume parsing can be CPU/memory intensive or exposed to decompression bombs; perform it in bounded background work with strict limits.
- CSV scans and full semantic comparisons should use prebuilt in-memory/indexed reference data, not reload 10k/20k-row files for every call.
- Keep raw resumes/reports out of application logs and response caches.

## M. Windows and local-development compatibility

- Use `pathlib.Path`, UTF-8 encoding, and configured paths; do not retain `/content`, Drive, or POSIX-only shell assumptions.
- TensorFlow, PyTorch, and Sentence Transformers must be version-tested against the selected Windows Python version. The local interpreter observed during audit is Python 3.14, which may not yet have compatible wheels for the required ML stack; select a notebook-compatible supported Python version after inspection.
- Avoid Linux-only `apt`, shell utilities, fork-based worker assumptions, and hardcoded path separators.
- MySQL drivers, GPU acceleration, file permission semantics, and model cache locations should be verified in a Windows virtual environment and in the target deployment OS separately.
- The reports exhibit character-decoding corruption (`â€”`, `â€¢`), so enforce UTF-8 decode/encode tests and retain original bytes where auditability matters.

## Proposed final project structure

This is a target structure only; it has **not** been created beyond this documentation file.

```text
AI_Career_Intelligence_Project/
├── ai/
│   ├── common/                 # settings, schemas, model registry, errors
│   ├── career_prediction/      # verbatim-preserved Colab logic after extraction
│   ├── skills/
│   ├── skill_gap/
│   ├── readiness/
│   ├── salary/
│   ├── recommendations/
│   ├── roadmap/
│   ├── resume/
│   ├── ats/
│   ├── jd_matching/
│   ├── interview/
│   └── explainability/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── repositories/
│   │   └── main.py
│   └── migrations/
├── database/
│   ├── schema/
│   └── seed/
├── datasets/
│   ├── reference/              # approved static catalogs
│   ├── training/               # immutable source/processed snapshots
│   └── examples/               # generated sample outputs, no PII
├── docs/
│   └── COLAB_TO_PRODUCTION_MAP.md
├── frontend/                   # intentionally not implemented yet
├── models/                     # preserved, read-only model artifacts
├── notebooks/
│   └── recovered/              # supplied Colab source, retained for parity tests
├── reports/                    # local/private generated reports; not source-controlled
└── tests/
    ├── parity/                 # Colab-vs-production fixtures
    ├── unit/
    └── integration/
```

## Safe validation performed

- Enumerated all files in the requested project directories.
- Confirmed the target code/notebook directories are empty and no root-level generated report/temp file exists.
- Read CSV headers/row counts and representative records without editing data.
- Opened the `.keras` ZIP manifest/config without loading model weights: it is a Keras 3.13.2 sequential 386-to-40 classifier.
- Inspected non-executing pickle metadata for the label encoder and scaler; did not deserialize untrusted/unknown serialized objects.
- Read the SBERT identifier and report JSONs; no mutation was performed.

## Required owner attention before implementation

1. Provide the recovered Colab notebook/Python implementation in `notebooks/` (including any helper files) so exact behavior, dependencies, formulas, and prompts can be mapped.
2. Confirm whether the personal resume outputs are authorized to remain in this workspace. They should be excluded from source control and moved to private generated storage in a later, explicitly approved change.
3. Preserve the five files in `models/` exactly. Do not retrain, rename, regenerate, or delete them.
4. Resolve the observed roadmap role-key mismatch (`ml engineer` versus the role map key) from the recovered source; do not patch it speculatively.
5. Confirm the intended MySQL deployment/credentials policy and whether any LLM provider is part of the authoritative Colab behavior.

