"""Export the preserved models without training; run only in the export environment."""
import argparse
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
import tensorflow as tf
import torch
from transformers import AutoModel


def export_classifier(source, target):
    model = tf.keras.models.load_model(source, compile=False)
    nodes, weights = [], []
    current = 'features'
    for index, layer in enumerate(model.layers):
        if isinstance(layer, tf.keras.layers.Dropout):
            continue
        if not isinstance(layer, tf.keras.layers.Dense):
            raise ValueError(f'Unsupported classifier layer: {layer.__class__.__name__}')
        kernel, bias = layer.get_weights()
        k, b, linear, output = f'w{index}', f'b{index}', f'linear{index}', f'out{index}'
        weights += [numpy_helper.from_array(kernel.astype(np.float32), k), numpy_helper.from_array(bias.astype(np.float32), b)]
        nodes.append(helper.make_node('Gemm', [current, k, b], [linear]))
        activation = layer.activation.__name__
        if activation == 'relu':
            nodes.append(helper.make_node('Relu', [linear], [output]))
        elif activation == 'softmax':
            nodes.append(helper.make_node('Softmax', [linear], [output], axis=1))
        else:
            raise ValueError(f'Unsupported classifier activation: {activation}')
        current = output
    graph = helper.make_graph(nodes, 'career_classifier', [helper.make_tensor_value_info('features', TensorProto.FLOAT, ['batch', 386])], [helper.make_tensor_value_info(current, TensorProto.FLOAT, ['batch', 40])], weights)
    result = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 17)], ir_version=9)
    onnx.checker.check_model(result)
    onnx.save(result, target)


def export_encoder(source, target):
    encoder = AutoModel.from_pretrained(source, local_files_only=True, attn_implementation='eager').eval()

    class Encoder(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model = encoder

        def forward(self, input_ids, attention_mask, token_type_ids):
            return self.model(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids, return_dict=False)[0]

    dummy = torch.ones((1, 8), dtype=torch.long)
    with torch.no_grad():
        torch.onnx.export(Encoder().eval(), (dummy, dummy, torch.zeros_like(dummy)), target,
                          input_names=['input_ids', 'attention_mask', 'token_type_ids'], output_names=['last_hidden_state'],
                          dynamic_axes={name: {0: 'batch', 1: 'sequence'} for name in ('input_ids', 'attention_mask', 'token_type_ids', 'last_hidden_state')},
                          opset_version=17, dynamo=False)
    onnx.checker.check_model(onnx.load(target))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sbert', required=True)
    parser.add_argument('--classifier', default='models/career_model.keras')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    export_classifier(args.classifier, str(output / 'career.onnx'))
    export_encoder(args.sbert, str(output / 'sbert.onnx'))
