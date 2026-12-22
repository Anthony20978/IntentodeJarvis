import math
import unittest
from jarvis.ai.tensor import Tensor, get_device_manager, set_device_manager
from jarvis.ai.device import DeviceManager
from jarvis.ai.activations import (
    relu,
    relu_derivative,
    sigmoid,
    sigmoid_derivative,
    tanh,
    tanh_derivative,
    gelu,
    gelu_derivative,
    softmax,
    softmax_jacobian,
    apply_activation,
    activation_derivative,
)
class TestActivations(unittest.TestCase):
    def setUp(self):
        self.previous_manager = get_device_manager()
        set_device_manager(DeviceManager(device="cpu"))
    def tearDown(self):
        set_device_manager(self.previous_manager)
    def assertTensorAlmostEqual(self, tensor, expected, places=6):
        self.assertIsInstance(tensor, Tensor)
        actual = tensor.to_list()
        if not isinstance(actual, list):
            actual = [actual]
        expected = expected if isinstance(expected, list) else [expected]
        self.assertEqual(len(actual), len(expected))
        def flatten(values):
            result = []
            for value in values:
                if isinstance(value, list):
                    result.extend(flatten(value))
                else:
                    result.append(float(value))
            return result
        for a, b in zip(flatten(actual), flatten(expected)):
            self.assertAlmostEqual(a, b, places=places)
    def test_relu(self):
        self.assertTensorAlmostEqual(
            relu(Tensor([-2, -1, 0, 1, 2])),
            [0, 0, 0, 1, 2],
        )
    def test_relu_derivative(self):
        self.assertTensorAlmostEqual(
            relu_derivative(Tensor([-1, 0, 1])),
            [0, 0, 1],
        )
    def test_sigmoid(self):
        result = sigmoid(Tensor([-1000, 0, 1000]))
        self.assertTensorAlmostEqual(result, [0, 0.5, 1])
    def test_sigmoid_derivative(self):
        self.assertTensorAlmostEqual(
            sigmoid_derivative(Tensor([0])),
            [0.25],
        )
    def test_tanh(self):
        self.assertTensorAlmostEqual(
            tanh(Tensor([0])),
            [0],
        )
    def test_tanh_derivative(self):
        self.assertTensorAlmostEqual(
            tanh_derivative(Tensor([0])),
            [1],
        )
    def test_gelu(self):
        result = gelu(Tensor([0, 1, -1]))
        expected = [
            0,
            0.5 * (1 + math.erf(1 / math.sqrt(2))),
            -0.5 * (1 - math.erf(1 / math.sqrt(2))),
        ]
        self.assertTensorAlmostEqual(result, expected, places=5)
    def test_gelu_derivative(self):
        result = gelu_derivative(Tensor([0]))
        self.assertTensorAlmostEqual(result, [0.5])
    def test_softmax(self):
        result = softmax(Tensor([1, 2, 3]))
        total = sum(result.to_list())
        self.assertAlmostEqual(total, 1.0)
        self.assertEqual(result.shape, (3,))
    def test_softmax_multiple_groups(self):
        result = softmax(Tensor([[1, 2], [3, 4]]))
        values = result.to_list()
        for row in values:
            self.assertAlmostEqual(sum(row), 1.0)
    def test_softmax_large_values(self):
        result = softmax(Tensor([1000, 1001]))
        self.assertAlmostEqual(sum(result.to_list()), 1.0)
    def test_softmax_jacobian(self):
        result = softmax_jacobian(Tensor([1, 2]))
        self.assertEqual(result.shape, (2, 2))
        values = result.to_list()
        self.assertAlmostEqual(values[0][0], values[1][1])
        self.assertAlmostEqual(values[0][1], values[1][0])
    def test_apply_activation(self):
        result = apply_activation("relu", Tensor([-1, 2]))
        self.assertTensorAlmostEqual(result, [0, 2])
    def test_activation_derivative(self):
        result = activation_derivative("relu", Tensor([-1, 2]))
        self.assertTensorAlmostEqual(result, [0, 1])
    def test_softmax_derivative_requires_jacobian(self):
        with self.assertRaises(ValueError):
            activation_derivative("softmax", Tensor([1, 2]))
    def test_invalid_tensor(self):
        with self.assertRaises(TypeError):
            relu([1, 2])
    def test_unknown_activation(self):
        with self.assertRaises(ValueError):
            apply_activation("unknown", Tensor([1]))
    def test_unknown_derivative(self):
        with self.assertRaises(ValueError):
            activation_derivative("unknown", Tensor([1]))
    def test_softmax_scalar(self):
        with self.assertRaises(ValueError):
            softmax(Tensor(1))
    def test_softmax_empty_dimension(self):
        with self.assertRaises(ValueError):
            softmax(Tensor([], shape=(0,)))
if __name__ == "__main__":
    unittest.main()