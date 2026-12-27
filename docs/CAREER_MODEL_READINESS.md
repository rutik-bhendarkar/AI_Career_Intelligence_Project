# Career model readiness

The image export stage downloads `sentence-transformers/all-MiniLM-L6-v2` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` and exports its transformer and the original Keras classifier to ONNX without retraining. Build-time parity tests compare normalized mean-pooled embeddings, classifier probabilities and labels against the originals. The final image contains only the ONNX graphs and tokenizer, uses CPU and offline mode, and does not install TensorFlow, Keras, PyTorch or Sentence Transformers. The original local models remain available for training and parity verification. Building requires access to Hugging Face and package indexes.

`requirements-export.txt` is restricted to the export stage; `requirements-production.txt` contains runtime dependencies. The GitHub Actions workflow runs the real image offline and tests 512 MiB and 1 GiB container limits with a 20% peak-memory headroom target. Passing local Windows tests alone does not establish Railway memory headroom.

After startup, one background thread loads the encoder and classifier. `GET /api/models/readiness` returns `200 {"status":"ready"}` when complete. During initialization it returns `503` with `status` set to `uninitialized` or `loading` and `Retry-After: 5`; a failed initialization returns `503` with `status: failed`. The API process must be restarted after correcting a failed initialization. This state is per process; use the configured single worker.

Career prediction accepts one inference at a time per worker. Concurrent requests receive a structured `503 model_busy`; callers may retry. A timed-out inference may finish in the background, but its worker cannot write to the request's database session. The caller should not treat a timeout as a successful prediction.

Stage logs report elapsed time and process RSS where available, without resume text. A Railway proxy failure or process termination cannot be reported by this endpoint. Check Railway logs and memory metrics when startup repeatedly fails. `/api/health` remains a liveness/database check and does not prove model readiness.
