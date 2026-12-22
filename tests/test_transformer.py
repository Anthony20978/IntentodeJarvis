import unittest
import math
from jarvis.ai.tensor import Tensor
from jarvis.ai.transformer import (
    TokenEmbedding,
    PositionalEncoding,
    LayerNorm,
    MultiHeadSelfAttention,
    FeedForward,
    TransformerBlock,
    TransformerLanguageModel,
)
class TestTokenEmbedding(unittest.TestCase):
    def test_forward_shape(self):
        embedding = TokenEmbedding(20, 8, seed=1)
        self.assertEqual(embedding.forward([1, 2, 3]).shape, (3, 8))
    def test_seed_reproducibility(self):
        first = TokenEmbedding(vocab_size=10, embedding_dim=4, seed=42)
        second = TokenEmbedding(vocab_size=10, embedding_dim=4, seed=42)
        first_output = first.forward([1, 2])
        second_output = second.forward([1, 2])
        self.assertEqual(
            first_output.to_list(),
            second_output.to_list(),
        )
    def test_reject_invalid_token(self):
        with self.assertRaises((ValueError, TypeError)):
            TokenEmbedding(10, 4).forward([10])
    def test_reject_negative_token(self):
        with self.assertRaises((ValueError, TypeError)):
            TokenEmbedding(10, 4).forward([-1])
    def test_reject_empty_sequence(self):
        with self.assertRaises(ValueError):
            TokenEmbedding(10, 4).forward([])
    def test_backward_shape_and_accumulation(self):
        embedding = TokenEmbedding(10, 4, seed=1)
        embedding.forward([2, 2, 3])
        embedding.backward(Tensor.ones((3, 4)))
        self.assertEqual(embedding.grad_weights.shape, (10, 4))
        self.assertEqual(
            embedding.grad_weights.to_list()[2],
            [2.0] * 4,
        )
        self.assertEqual(
            embedding.grad_weights.to_list()[3],
            [1.0] * 4,
        )
    def test_backward_requires_forward(self):
        with self.assertRaises(RuntimeError):
            TokenEmbedding(10, 4).backward(Tensor.ones((1, 4)))
class TestPositionalEncoding(unittest.TestCase):
    def test_forward_shape(self):
        encoding = PositionalEncoding(8, max_length=10)
        self.assertEqual(encoding.forward(Tensor.zeros((4, 8))).shape, (4, 8))
    def test_encoding_changes_input(self):
        encoding = PositionalEncoding(8)
        inputs = Tensor.zeros((3, 8))
        self.assertNotEqual(
            encoding.forward(inputs).to_list(),
            inputs.to_list(),
        )
    def test_reject_sequence_too_long(self):
        encoding = PositionalEncoding(4, max_length=2)
        with self.assertRaises(ValueError):
            encoding.forward(Tensor.zeros((3, 4)))
    def test_backward_is_identity(self):
        encoding = PositionalEncoding(4)
        gradients = Tensor([[1, 2, 3, 4]])
        self.assertEqual(
            encoding.backward(gradients).to_list(),
            gradients.to_list(),
        )
class TestLayerNorm(unittest.TestCase):
    def test_forward_shape(self):
        layer = LayerNorm(4)
        output = layer.forward(Tensor([[1, 2, 3, 4], [5, 6, 7, 8]]))
        self.assertEqual(output.shape, (2, 4))
    def test_normalizes_values(self):
        output = LayerNorm(4).forward(Tensor([[1, 2, 3, 4]]))
        self.assertAlmostEqual(sum(output.data) / 4, 0.0, places=5)
    def test_reject_wrong_dimensions(self):
        with self.assertRaises(ValueError):
            LayerNorm(4).forward(Tensor([[1, 2, 3]]))
    def test_backward_shape(self):
        layer = LayerNorm(4)
        layer.forward(Tensor([[1, 2, 3, 4], [5, 6, 7, 8]]))
        result = layer.backward(Tensor.ones((2, 4)))
        self.assertEqual(result.shape, (2, 4))
    def test_backward_parameter_gradients(self):
        layer = LayerNorm(4)
        layer.forward(Tensor([[1, 2, 3, 4]]))
        layer.backward(Tensor.ones((1, 4)))
        self.assertEqual(layer.grad_gamma.shape, (4,))
        self.assertEqual(layer.grad_beta.to_list(), [1.0] * 4)
    def test_backward_requires_forward(self):
        with self.assertRaises(RuntimeError):
            LayerNorm(4).backward(Tensor.ones((1, 4)))
    def test_backward_rejects_wrong_shape(self):
        layer = LayerNorm(4)
        layer.forward(Tensor([[1, 2, 3, 4]]))
        with self.assertRaises(ValueError):
            layer.backward(Tensor.ones((1, 3)))
class TestMultiHeadSelfAttention(unittest.TestCase):
    def setUp(self):
        self.inputs = Tensor([[1, 2, 3, 4], [5, 6, 7, 8], [2, 3, 4, 5]])
    def test_forward_shape(self):
        attention = MultiHeadSelfAttention(4, 2, seed=1)
        self.assertEqual(attention.forward(self.inputs).shape, (3, 4))
    def test_causal_attention_ignores_future_tokens(self):
        attention = MultiHeadSelfAttention(4, 2, causal=True, seed=42)
        first = Tensor([[1, 2, 3, 4], [5, 6, 7, 8]])
        second = Tensor([[1, 2, 3, 4], [50, 60, 70, 80]])
        first_output = attention.forward(first)
        second_output = attention.forward(second)
        self.assertEqual(
            first_output.to_list()[0],
            second_output.to_list()[0],
        )
    def test_reject_incompatible_dimensions(self):
        with self.assertRaises(ValueError):
            MultiHeadSelfAttention(7, 2)
    def test_reject_zero_heads(self):
        with self.assertRaises((ValueError, ZeroDivisionError)):
            MultiHeadSelfAttention(8, 0)
    def test_backward_shape(self):
        attention = MultiHeadSelfAttention(4, 2, seed=1)
        attention.forward(self.inputs)
        result = attention.backward(Tensor.ones((3, 4)))
        self.assertEqual(result.shape, (3, 4))
    def test_backward_requires_forward(self):
        attention = MultiHeadSelfAttention(4, 2)
        with self.assertRaises(RuntimeError):
            attention.backward(Tensor.ones((3, 4)))
    def test_backward_gradients_are_finite(self):
        attention = MultiHeadSelfAttention(4, 2, seed=1)
        attention.forward(self.inputs)
        result = attention.backward(Tensor.ones((3, 4)))
        self.assertTrue(all(math.isfinite(value) for value in result.data))
class TestFeedForward(unittest.TestCase):
    def test_forward_shape(self):
        layer = FeedForward(8, 16, seed=1)
        self.assertEqual(layer.forward(Tensor.zeros((3, 8))).shape, (3, 8))
    def test_backward_shape(self):
        layer = FeedForward(8, 16, seed=1)
        layer.forward(Tensor.ones((3, 8)))
        result = layer.backward(Tensor.ones((3, 8)))
        self.assertEqual(result.shape, (3, 8))
class TestTransformerBlock(unittest.TestCase):
    def test_forward_shape(self):
        block = TransformerBlock(8, 2, 16, seed=1)
        self.assertEqual(block.forward(Tensor.zeros((3, 8))).shape, (3, 8))
    def test_backward_shape(self):
        block = TransformerBlock(8, 2, 16, seed=1)
        block.forward(Tensor.ones((3, 8)))
        result = block.backward(Tensor.ones((3, 8)))
        self.assertEqual(result.shape, (3, 8))
    def test_backward_gradients_are_finite(self):
        block = TransformerBlock(8, 2, 16, seed=1)
        block.forward(Tensor.ones((3, 8)))
        result = block.backward(Tensor.ones((3, 8)))
        self.assertTrue(all(math.isfinite(value) for value in result.data))
class TestTransformerLanguageModel(unittest.TestCase):
    def create_model(self):
        return TransformerLanguageModel(vocab_size=20, embedding_dim=8, num_heads=2, hidden_dim=16, num_layers=2, max_length=10, seed=42)
    def test_forward_shape(self):
        self.assertEqual(self.create_model().forward([1, 2, 3]).shape, (3, 20))
    def test_probabilities_shape(self):
        self.assertEqual(self.create_model().probabilities([1, 2, 3]).shape, (20,))
    def test_probabilities_sum_to_one(self):
        probabilities = self.create_model().probabilities([1, 2, 3])
        self.assertAlmostEqual(sum(probabilities.to_list()), 1.0, places=6)
    def test_probabilities_are_valid(self):
        probabilities = self.create_model().probabilities([1, 2, 3])
        self.assertTrue(all(0 <= value <= 1 for value in probabilities.data))
    def test_predict_next(self):
        prediction = self.create_model().predict_next([1, 2, 3])
        self.assertIsInstance(prediction, int)
        self.assertGreaterEqual(prediction, 0)
        self.assertLess(prediction, 20)
    def test_reject_invalid_token(self):
        with self.assertRaises((ValueError, TypeError)):
            self.create_model().forward([1, 20])
    def test_reject_empty_sequence(self):
        with self.assertRaises(ValueError):
            self.create_model().forward([])
    def test_reject_sequence_too_long(self):
        with self.assertRaises(ValueError):
            self.create_model().forward([1] * 11)
    def test_reject_incompatible_heads(self):
        with self.assertRaises(ValueError):
            TransformerLanguageModel(20, embedding_dim=7, num_heads=2)
    def test_backward_shape_and_gradients(self):
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        result = model.backward(Tensor.ones(logits.shape))
        self.assertIsNone(result)
        self.assertEqual(model.embedding.grad_weights.shape, (20, 8))
        self.assertEqual(model.final_norm.grad_gamma.shape, (8,))
    def test_backward_rejects_wrong_shape(self):
        model = self.create_model()
        model.forward([1, 2, 3])
        with self.assertRaises(ValueError):
            model.backward(Tensor.ones((3, 19)))
    def test_backward_requires_forward(self):
        model = self.create_model()
        with self.assertRaises((RuntimeError, ValueError)):
            model.backward(Tensor.ones((3, 20)))
    def test_backward_accumulates_gradients(self):
        model = self.create_model()
        tokens = [1, 2, 3]
        def flatten(values):
            result = []
            for value in values:
                if isinstance(value, (list, tuple)):
                    result.extend(flatten(value))
                else:
                    result.append(value)
            return result
        logits = model.forward(tokens)
        model.backward(Tensor.ones(logits.shape))
        first_embedding = flatten(model.embedding.grad_weights.to_list())
        first_output = flatten(model.output.weight_gradients.to_list())
        first_norm = flatten(model.final_norm.grad_gamma.to_list())
        model.backward(Tensor.ones(logits.shape), accumulate=True)
        second_embedding = flatten(model.embedding.grad_weights.to_list())
        second_output = flatten(model.output.weight_gradients.to_list())
        second_norm = flatten(model.final_norm.grad_gamma.to_list())
        for previous, current in zip(first_embedding, second_embedding):
            self.assertAlmostEqual(current, previous * 2, places=5)
        for previous, current in zip(first_output, second_output):
            self.assertAlmostEqual(current, previous * 2, places=5)
        for previous, current in zip(first_norm, second_norm):
            self.assertAlmostEqual(current, previous * 2, places=5)
    def test_zero_grad_resets_all_components(self):
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        model.backward(Tensor.ones(logits.shape))
        model.zero_grad()
        self.assertEqual(
            model.embedding.grad_weights.to_list(),
            [[0.0] * 8 for _ in range(20)],
        )
        self.assertIsNone(model.output.weight_gradients)
        self.assertIsNone(model.blocks[0].attention.query.weight_gradients)
        self.assertIsNone(model.blocks[0].feed_forward.first.weight_gradients)
        self.assertEqual(
            model.final_norm.grad_gamma.to_list(),
            [0.0] * 8,
        )
        self.assertEqual(
            model.blocks[0].norm1.grad_beta.to_list(),
            [0.0] * 8,
        )
    def test_backward_rejects_invalid_accumulate(self):
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        with self.assertRaises(TypeError):
            model.backward(Tensor.ones(logits.shape), accumulate=1)
    def test_named_parameters_contains_all_trainable_parameters(self):
        model = self.create_model()
        parameters = model.named_parameters()
        self.assertIn("embedding.weights", parameters)
        self.assertIn("final_norm.gamma", parameters)
        self.assertIn("output.weights", parameters)
        self.assertIn("blocks.0.attention.query.weights", parameters)
        self.assertIn("blocks.0.feed_forward.first.weights", parameters)
        self.assertIn("blocks.1.norm2.beta", parameters)
        self.assertTrue(all(isinstance(value, Tensor) for value in parameters.values()))
    def test_apply_gradients_updates_parameters(self):
        from jarvis.ai.optimizers import SGD
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        model.backward(Tensor.ones(logits.shape))
        before = {name: list(value.data) for name, value in model.named_parameters().items()}
        optimizers = {name: SGD(0.01) for name in model.named_parameters()}
        model.apply_gradients(optimizers)
        after = model.named_parameters()
        self.assertTrue(any(before[name] != after[name].data for name in before))
    def test_apply_gradients_rejects_missing_optimizer(self):
        from jarvis.ai.optimizers import SGD
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        model.backward(Tensor.ones(logits.shape))
        optimizers = {name: SGD(0.01) for name in model.named_parameters()}
        optimizers.pop("embedding.weights")
        with self.assertRaises(ValueError):
            model.apply_gradients(optimizers)
    def test_apply_gradients_rejects_shared_optimizer(self):
        from jarvis.ai.optimizers import SGD
        model = self.create_model()
        logits = model.forward([1, 2, 3])
        model.backward(Tensor.ones(logits.shape))
        shared_optimizer = SGD(0.01)
        optimizers = {name: shared_optimizer for name in model.named_parameters()}
        with self.assertRaises(ValueError):
            model.apply_gradients(optimizers)
if __name__ == "__main__":
    unittest.main()