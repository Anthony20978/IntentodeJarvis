import unittest
from jarvis.ai.tensor import Tensor, get_device_manager, set_device_manager
from jarvis.ai.device import DeviceManager
from jarvis.ai.layers import Dense
from jarvis.ai.optimizers import SGD
def flatten(values):
    result = []
    if isinstance(values, (list, tuple)):
        for value in values:
            result.extend(flatten(value))
    else:
        result.append(float(values))
    return result
class TestDense(unittest.TestCase):
    def setUp(self):
        self.previous_manager = get_device_manager()
        set_device_manager(DeviceManager(device="cpu"))
    def tearDown(self):
        set_device_manager(self.previous_manager)
    def assertTensorAlmostEqual(self, tensor, expected, places=7):
        self.assertIsInstance(tensor, Tensor)
        actual = flatten(tensor.to_list())
        expected = flatten(expected)
        self.assertEqual(len(actual), len(expected))
        for actual_value, expected_value in zip(actual, expected):
            self.assertAlmostEqual(actual_value, expected_value, places=places)
    def test_create_layer(self):
        layer = Dense(3, 2)
        self.assertEqual(layer.weights.shape, (3, 2))
        self.assertEqual(layer.bias.shape, (2,))
        self.assertEqual(layer.activation, "relu")
    def test_seed_reproducibility(self):
        first = Dense(2, 3, seed=42)
        second = Dense(2, 3, seed=42)
        self.assertTensorAlmostEqual(first.weights, second.weights.to_list())
    def test_forward_shape(self):
        layer = Dense(3, 2, activation="none", seed=1)
        inputs = Tensor([1, 2, 3, 4, 5, 6], shape=(2, 3))
        output = layer.forward(inputs)
        self.assertEqual(output.shape, (2, 2))
    def test_forward_calculation(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor([1, 2, 3, 4], shape=(2, 2))
        layer.bias = Tensor([0.5, -0.5])
        inputs = Tensor([1, 2], shape=(1, 2))
        output = layer.forward(inputs)
        self.assertTensorAlmostEqual(output, [7.5, 9.5])
    def test_forward_multiple_samples(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor([1, 0, 0, 1], shape=(2, 2))
        layer.bias = Tensor([1, 2])
        inputs = Tensor([1, 2, 3, 4], shape=(2, 2))
        output = layer.forward(inputs)
        self.assertTensorAlmostEqual(output, [[2, 4], [4, 6]])
    def test_relu_activation(self):
        layer = Dense(2, 2, activation="relu")
        layer.weights = Tensor([1, 0, 0, 1], shape=(2, 2))
        layer.bias = Tensor([-2, 1])
        inputs = Tensor([1, 2], shape=(1, 2))
        output = layer.forward(inputs)
        self.assertTensorAlmostEqual(output, [0, 3])
    def test_backward_shapes(self):
        layer = Dense(3, 2, activation="none", seed=1)
        inputs = Tensor([1, 2, 3, 4, 5, 6], shape=(2, 3))
        layer.forward(inputs)
        gradients = Tensor([1, 1, 1, 1], shape=(2, 2))
        input_gradients = layer.backward(gradients)
        self.assertEqual(input_gradients.shape, (2, 3))
        self.assertEqual(layer.weight_gradients.shape, (3, 2))
        self.assertEqual(layer.bias_gradients.shape, (2,))
    def test_backward_calculation(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor([1, 2, 3, 4], shape=(2, 2))
        inputs = Tensor([1, 2], shape=(1, 2))
        layer.forward(inputs)
        gradients = Tensor([5, 6], shape=(1, 2))
        input_gradients = layer.backward(gradients)
        self.assertTensorAlmostEqual(
            layer.weight_gradients, [5, 6, 10, 12]
        )
        self.assertTensorAlmostEqual(layer.bias_gradients, [5, 6])
        self.assertTensorAlmostEqual(input_gradients, [17, 39])
    def test_backward_multiple_samples(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor([1, 0, 0, 1], shape=(2, 2))
        inputs = Tensor([1, 2, 3, 4], shape=(2, 2))
        layer.forward(inputs)
        gradients = Tensor([1, 2, 3, 4], shape=(2, 2))
        layer.backward(gradients)
        self.assertTensorAlmostEqual(
            layer.weight_gradients, [10, 14, 14, 20]
        )
        self.assertTensorAlmostEqual(layer.bias_gradients, [4, 6])
    def test_apply_gradients(self):
        layer = Dense(2, 1, activation="none")
        layer.weights = Tensor([1, 2], shape=(2, 1))
        inputs = Tensor([1, 1], shape=(1, 2))
        layer.forward(inputs)
        layer.backward(Tensor([2], shape=(1, 1)))
        weight_optimizer = SGD(learning_rate=0.1)
        bias_optimizer = SGD(learning_rate=0.1)
        layer.apply_gradients(weight_optimizer, bias_optimizer)
        self.assertTensorAlmostEqual(layer.weights, [0.8, 1.8])
        self.assertTensorAlmostEqual(layer.bias, [-0.2])
    def test_apply_gradients_requires_backward(self):
        layer = Dense(2, 1)
        with self.assertRaises(RuntimeError):
            layer.apply_gradients(SGD(), SGD())
    def test_apply_gradients_requires_separate_optimizers(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 1], shape=(1, 2)))
        layer.backward(Tensor([1], shape=(1, 1)))
        optimizer = SGD()
        with self.assertRaises(ValueError):
            layer.apply_gradients(optimizer, optimizer)
    def test_backward_requires_forward(self):
        layer = Dense(2, 1)
        with self.assertRaises(RuntimeError):
            layer.backward(Tensor([1], shape=(1, 1)))
    def test_invalid_input_shape(self):
        layer = Dense(3, 2)
        with self.assertRaises(ValueError):
            layer.forward(Tensor([1, 2], shape=(1, 2)))
    def test_invalid_input_dimensions(self):
        layer = Dense(2, 1)
        with self.assertRaises(ValueError):
            layer.forward(Tensor([1, 2]))
    def test_empty_batch(self):
        layer = Dense(2, 1)
        with self.assertRaises(ValueError):
            layer.forward(Tensor([], shape=(0, 2)))
    def test_invalid_gradient_shape(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 2], shape=(1, 2)))
        with self.assertRaises(ValueError):
            layer.backward(Tensor([1, 2], shape=(1, 2)))
    def test_invalid_input_type(self):
        layer = Dense(2, 1)
        with self.assertRaises(TypeError):
            layer.forward([1, 2])
    def test_invalid_gradient_type(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 2], shape=(1, 2)))
        with self.assertRaises(TypeError):
            layer.backward([1])
    def test_invalid_activation(self):
        with self.assertRaises(ValueError):
            Dense(2, 1, activation="softmax")
    def test_invalid_activation_type(self):
        with self.assertRaises(TypeError):
            Dense(2, 1, activation=123)
    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            Dense(0, 2)
        with self.assertRaises(ValueError):
            Dense(2, -1)
    def test_invalid_dimension_type(self):
        with self.assertRaises(TypeError):
            Dense(2.5, 1)
        with self.assertRaises(TypeError):
            Dense(2, True)
    def test_invalid_seed(self):
        with self.assertRaises(TypeError):
            Dense(2, 1, seed=1.5)
    def test_zero_grad(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 2], shape=(1, 2)))
        layer.backward(Tensor([1], shape=(1, 1)))
        layer.zero_grad()
        self.assertIsNone(layer.weight_gradients)
        self.assertIsNone(layer.bias_gradients)
    def test_parameters(self):
        layer = Dense(2, 1)
        weights, bias = layer.parameters()
        self.assertIs(weights, layer.weights)
        self.assertIs(bias, layer.bias)
    def test_backward_accumulates_gradients(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 1], shape=(1, 2)))
        layer.backward(Tensor([2], shape=(1, 1)))
        layer.forward(Tensor([2, 1], shape=(1, 2)))
        layer.backward(Tensor([3], shape=(1, 1)), accumulate=True)
        self.assertTensorAlmostEqual(layer.weight_gradients, [8, 5])
        self.assertTensorAlmostEqual(layer.bias_gradients, [5])
    def test_backward_does_not_accumulate_by_default(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 1], shape=(1, 2)))
        layer.backward(Tensor([2], shape=(1, 1)))
        layer.forward(Tensor([2, 1], shape=(1, 2)))
        layer.backward(Tensor([3], shape=(1, 1)))
        self.assertTensorAlmostEqual(layer.weight_gradients, [6, 3])
        self.assertTensorAlmostEqual(layer.bias_gradients, [3])
if __name__ == "__main__":
    unittest.main()