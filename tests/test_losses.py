import unittest
from jarvis.ai.tensor import Tensor
from jarvis.ai.losses import (
    mean_squared_error,
    mean_squared_error_gradient,
    cross_entropy,
    cross_entropy_gradient,
)
class TestLosses(unittest.TestCase):
    def test_mean_squared_error(self):
        predictions = Tensor([1, 2, 3])
        targets = Tensor([2, 2, 5])
        self.assertAlmostEqual(
            mean_squared_error(predictions, targets),
            5.0 / 3.0
        )
    def test_mean_squared_error_gradient(self):
        predictions = Tensor([1, 2, 3])
        targets = Tensor([2, 2, 5])
        result = mean_squared_error_gradient(predictions, targets)
        expected = Tensor([-2.0 / 3.0, 0.0, -4.0 / 3.0])
        for actual, wanted in zip(result.data, expected.data):
            self.assertAlmostEqual(actual, wanted)
    def test_mse_rejects_different_shapes(self):
        with self.assertRaises(ValueError):
            mean_squared_error(Tensor([1, 2]), Tensor([1]))
    def test_mse_rejects_empty_tensors(self):
        with self.assertRaises(ValueError):
            mean_squared_error(Tensor([]), Tensor([]))
    def test_cross_entropy_vector(self):
        logits = Tensor([2.0, 1.0, 0.1])
        result = cross_entropy(logits, 0)
        self.assertGreater(result, 0.0)
    def test_cross_entropy_prefers_correct_prediction(self):
        good = cross_entropy(Tensor([5.0, 1.0]), 0)
        bad = cross_entropy(Tensor([1.0, 5.0]), 0)
        self.assertLess(good, bad)
    def test_cross_entropy_matrix(self):
        logits = Tensor([[3.0, 1.0], [1.0, 3.0]])
        result = cross_entropy(logits, [0, 1])
        self.assertGreaterEqual(result, 0.0)
    def test_cross_entropy_gradient_vector(self):
        logits = Tensor([2.0, 1.0])
        gradient = cross_entropy_gradient(logits, 0)
        self.assertEqual(gradient.shape, (2,))
        self.assertLess(gradient.data[0], 0.0)
        self.assertGreater(gradient.data[1], 0.0)
        self.assertAlmostEqual(sum(gradient.data), 0.0)
    def test_cross_entropy_gradient_matrix(self):
        logits = Tensor([[2.0, 1.0], [1.0, 2.0]])
        gradient = cross_entropy_gradient(logits, [0, 1])
        self.assertEqual(gradient.shape, (2, 2))
        self.assertAlmostEqual(sum(gradient.data[:2]), 0.0)
        self.assertAlmostEqual(sum(gradient.data[2:]), 0.0)
    def test_cross_entropy_is_stable_for_large_logits(self):
        result = cross_entropy(Tensor([1000.0, 999.0]), 0)
        self.assertGreaterEqual(result, 0.0)
    def test_cross_entropy_rejects_invalid_target(self):
        with self.assertRaises(ValueError):
            cross_entropy(Tensor([1.0, 2.0]), 3)
    def test_cross_entropy_rejects_wrong_batch_size(self):
        with self.assertRaises(ValueError):
            cross_entropy(Tensor([[1.0, 2.0], [3.0, 4.0]]), [0])
    def test_cross_entropy_rejects_non_integer_target(self):
        with self.assertRaises(TypeError):
            cross_entropy(Tensor([1.0, 2.0]), 1.5)
    def test_rejects_non_tensor_logits(self):
        with self.assertRaises(TypeError):
            cross_entropy([1.0, 2.0], 0)
if __name__ == "__main__":
    unittest.main()