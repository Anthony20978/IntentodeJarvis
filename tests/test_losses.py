import unittest
from jarvis.ai.tensor import Tensor, get_device_manager, set_device_manager
from jarvis.ai.device import DeviceManager
from jarvis.ai.losses import (
    mean_squared_error,
    mean_squared_error_gradient,
    cross_entropy,
    cross_entropy_gradient,
)
class TestLosses(unittest.TestCase):
    def setUp(self):
        self.previous_manager = get_device_manager()
        set_device_manager(DeviceManager(device="cpu"))
    def tearDown(self):
        set_device_manager(self.previous_manager)
    def test_mean_squared_error(self):
        result = mean_squared_error(Tensor([1, 2, 3]), Tensor([2, 2, 5]))
        self.assertAlmostEqual(result, 5.0 / 3.0)
    def test_mean_squared_error_gradient(self):
        result = mean_squared_error_gradient(
            Tensor([1, 2, 3]), Tensor([2, 2, 5])
        )
        expected = [-2.0 / 3.0, 0.0, -4.0 / 3.0]
        for actual, wanted in zip(result.to_list(), expected):
            self.assertAlmostEqual(actual, wanted)
    def test_mse_rejects_different_shapes(self):
        with self.assertRaises(ValueError):
            mean_squared_error(Tensor([1, 2]), Tensor([1]))
    def test_mse_rejects_empty_tensors(self):
        with self.assertRaises(ValueError):
            mean_squared_error(Tensor([]), Tensor([]))
    def test_cross_entropy_vector(self):
        self.assertGreater(cross_entropy(Tensor([2.0, 1.0, 0.1]), 0), 0.0)
    def test_cross_entropy_prefers_correct_prediction(self):
        good = cross_entropy(Tensor([5.0, 1.0]), 0)
        bad = cross_entropy(Tensor([1.0, 5.0]), 0)
        self.assertLess(good, bad)
    def test_cross_entropy_matrix(self):
        result = cross_entropy(Tensor([[3.0, 1.0], [1.0, 3.0]]), [0, 1])
        self.assertGreaterEqual(result, 0.0)
    def test_cross_entropy_gradient_vector(self):
        gradient = cross_entropy_gradient(Tensor([2.0, 1.0]), 0)
        values = gradient.to_list()
        self.assertEqual(gradient.shape, (2,))
        self.assertLess(values[0], 0.0)
        self.assertGreater(values[1], 0.0)
        self.assertAlmostEqual(sum(values), 0.0)
    def test_cross_entropy_gradient_matrix(self):
        gradient = cross_entropy_gradient(
            Tensor([[2.0, 1.0], [1.0, 2.0]]), [0, 1]
        )
        values = gradient.to_list()
        self.assertEqual(gradient.shape, (2, 2))
        for row in values:
            self.assertAlmostEqual(sum(row), 0.0)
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