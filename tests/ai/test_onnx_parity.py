"""Compare exported ONNX graphs with original trusted models (opt-in)."""
import os
import numpy as np
import pytest


@pytest.mark.skipif(not os.getenv('ONNX_PARITY_DIR'), reason='requires exported models and export dependencies')
def test_onnx_matches_original_models():
    import joblib
    import tensorflow as tf
    from sentence_transformers import SentenceTransformer
    from ai.career_recommendation.onnx_runtime import OnnxClassifier, OnnxSentenceTransformer

    path = os.environ['SBERT_MODEL_PATH']
    originals = SentenceTransformer(path, device='cpu', local_files_only=True)
    encoder = OnnxSentenceTransformer(os.environ['ONNX_PARITY_DIR'], path)
    texts = ['Python SQL and cloud security', '  Data science, résumé and statistics.  ', '', 'machine learning ' * 400, 'C++ systems engineer']
    expected = originals.encode(texts, batch_size=3, show_progress_bar=False)
    actual = encoder.encode(texts, batch_size=3)
    print('maximum embedding absolute difference', float(np.max(np.abs(actual - expected))))
    assert actual.shape == (len(texts), 384)
    np.testing.assert_allclose(actual, expected, rtol=3e-4, atol=3e-5)
    np.testing.assert_allclose(actual @ actual.T, expected @ expected.T, rtol=3e-4, atol=3e-5)
    np.testing.assert_allclose(encoder.encode(texts[0]), originals.encode(texts[0]), rtol=3e-4, atol=3e-5)
    scaler = joblib.load('models/scaler.pkl')
    labels = joblib.load('models/label_encoder.pkl')
    numeric = scaler.transform(np.array([[1, 6], [3, 12], [0, 0], [8, 25], [2, 10]]))
    original_features = np.hstack([expected, numeric]).astype(np.float32)
    onnx_features = np.hstack([actual, numeric]).astype(np.float32)
    assert original_features.shape == (len(texts), 386)
    keras = tf.keras.models.load_model('models/career_model.keras', compile=False)
    original_probabilities = np.asarray(keras(original_features, training=False))
    probabilities = OnnxClassifier(os.environ['ONNX_PARITY_DIR']).predict(onnx_features)
    print('maximum probability absolute difference', float(np.max(np.abs(probabilities - original_probabilities))))
    assert probabilities.shape == (len(texts), 40) and len(labels.classes_) == 40
    assert np.isfinite(probabilities).all()
    np.testing.assert_allclose(probabilities.sum(axis=1), 1, atol=1e-5)
    np.testing.assert_allclose(probabilities, original_probabilities, rtol=1e-3, atol=3e-5)
    np.testing.assert_array_equal(labels.inverse_transform(probabilities.argmax(axis=1)), labels.inverse_transform(original_probabilities.argmax(axis=1)))
