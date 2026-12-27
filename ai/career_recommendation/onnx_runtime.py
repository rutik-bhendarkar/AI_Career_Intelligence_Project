"""Offline CPU inference compatible with the preserved SBERT and Keras models."""
from pathlib import Path
import threading

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


def _session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), sess_options=options, providers=['CPUExecutionProvider'])


class OnnxClassifier:
    input_shape = (None, 386)
    output_shape = (None, 40)

    def __init__(self, directory):
        self.session = _session(Path(directory) / 'career.onnx')
        if self.session.get_inputs()[0].shape[-1] != 386 or self.session.get_outputs()[0].shape[-1] != 40:
            raise ValueError('Career classifier has an incompatible input or output shape.')

    def predict(self, features, verbose=0):
        del verbose
        return self.session.run(None, {'features': np.asarray(features, dtype=np.float32)})[0]


class OnnxSentenceTransformer:
    def __init__(self, directory, tokenizer_path):
        self.session = _session(Path(directory) / 'sbert.onnx')
        if self.session.get_outputs()[0].shape[-1] != 384:
            raise ValueError('Sentence encoder has an incompatible embedding dimension.')
        self.tokenizer = Tokenizer.from_file(str(Path(tokenizer_path) / 'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token='[PAD]')
        self._lock = threading.Lock()

    def encode(self, sentences, show_progress_bar=False, batch_size=32, **kwargs):
        del show_progress_bar
        if kwargs:
            raise ValueError('Unsupported encoder options')
        single = isinstance(sentences, str)
        texts = [sentences] if single else list(sentences)
        results = []
        with self._lock:
            for offset in range(0, len(texts), batch_size):
                batch = self.tokenizer.encode_batch([text.strip() for text in texts[offset:offset + batch_size]])
                inputs = {'input_ids': np.asarray([x.ids for x in batch], dtype=np.int64),
                          'attention_mask': np.asarray([x.attention_mask for x in batch], dtype=np.int64),
                          'token_type_ids': np.asarray([x.type_ids for x in batch], dtype=np.int64)}
                hidden = self.session.run(None, inputs)[0]
                mask = inputs['attention_mask'][..., None].astype(np.float32)
                pooled = (hidden * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
                pooled /= np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12, None)
                results.append(pooled)
        output = np.concatenate(results) if results else np.empty((0, 384), dtype=np.float32)
        return output[0] if single else output
