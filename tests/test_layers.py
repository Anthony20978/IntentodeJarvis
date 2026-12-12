import unittest
from jarvis.ai.tensor import Tensor
from jarvis.ai.layers import Dense
from jarvis.ai.optimizers import SGD
class TestDense(unittest.TestCase):
    def test_create_layer(self):
        layer = Dense(3, 2)
        self.assertEqual(layer.weights.shape, (3, 2))
        self.assertEqual(layer.bias.shape, (2,))
        self.assertEqual(layer.activation, "relu")
    def test_seed_reproducibility(self):
        first = Dense(2, 3, seed=42)
        second = Dense(2, 3, seed=42)
        self.assertEqual(first.weights.data, second.weights.data)
    def test_forward_shape(self):
        layer = Dense(3, 2, activation="none", seed=1)
        inputs = Tensor(
            [1, 2, 3, 4, 5, 6],
            shape=(2, 3),
        )
        output = layer.forward(inputs)
        self.assertEqual(output.shape, (2, 2))
    def test_forward_calculation(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        layer.bias = Tensor([0.5, -0.5])
        inputs = Tensor(
            [1, 2],
            shape=(1, 2),
        )
        output = layer.forward(inputs)
        # [1, 2] @ [[1, 2], [3, 4]] + [0.5, -0.5]
        self.assertAlmostEqual(output.data[0], 7.5)
        self.assertAlmostEqual(output.data[1], 9.5)
    def test_relu_activation(self):
        layer = Dense(2, 2, activation="relu")
        layer.weights = Tensor(
            [1, 0, 0, 1],
            shape=(2, 2),
        )
        layer.bias = Tensor([-2, 1])
        inputs = Tensor(
            [1, 2],
            shape=(1, 2),
        )
        output = layer.forward(inputs)
        self.assertEqual(output.data, [0.0, 3.0])
    def test_backward_shapes(self):
        layer = Dense(3, 2, activation="none", seed=1)
        inputs = Tensor(
            [1, 2, 3, 4, 5, 6],
            shape=(2, 3),
        )
        layer.forward(inputs)
        gradients = Tensor(
            [1, 1, 1, 1],
            shape=(2, 2),
        )
        input_gradients = layer.backward(gradients)
        self.assertEqual(input_gradients.shape, (2, 3))
        self.assertEqual(layer.weight_gradients.shape, (3, 2))
        self.assertEqual(layer.bias_gradients.shape, (2,))
    def test_backward_calculation(self):
        layer = Dense(2, 2, activation="none")
        layer.weights = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        inputs = Tensor(
            [1, 2],
            shape=(1, 2),
        )
        layer.forward(inputs)
        gradients = Tensor(
            [5, 6],
            shape=(1, 2),
        )
        input_gradients = layer.backward(gradients)
        # dW = entrada.T @ gradientes
        self.assertEqual(
            layer.weight_gradients.data,
            [5.0, 6.0, 10.0, 12.0],
        )
        # db = suma de gradientes por columna
        self.assertEqual(
            layer.bias_gradients.data,
            [5.0, 6.0],
        )
        # dEntrada = gradientes @ pesos.T
        self.assertEqual(
            input_gradients.data,
            [17.0, 39.0],
        )
    def test_apply_gradients(self):
        layer = Dense(2, 1, activation="none")
        layer.weights = Tensor(
            [1, 2],
            shape=(2, 1),
        )
        inputs = Tensor([1, 1], shape=(1, 2))
        layer.forward(inputs)
        gradients = Tensor([2], shape=(1, 1))
        layer.backward(gradients)
        weight_optimizer = SGD(learning_rate=0.1)
        bias_optimizer = SGD(learning_rate=0.1)
        layer.apply_gradients(weight_optimizer, bias_optimizer)
        self.assertAlmostEqual(layer.weights.data[0], 0.8)
        self.assertAlmostEqual(layer.weights.data[1], 1.8)
        self.assertAlmostEqual(layer.bias.data[0], -0.2)
    def test_apply_gradients_requires_backward(self):
        layer = Dense(2, 1)
        with self.assertRaises(RuntimeError):
            layer.apply_gradients(SGD(), SGD())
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
    def test_invalid_gradient_shape(self):
        layer = Dense(2, 1, activation="none")
        layer.forward(Tensor([1, 2], shape=(1, 2)))
        with self.assertRaises(ValueError):
            layer.backward(Tensor([1, 2], shape=(1, 2)))
    def test_invalid_activation(self):
        with self.assertRaises(ValueError):
            Dense(2, 1, activation="softmax")
    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            Dense(0, 2)
        with self.assertRaises(ValueError):
            Dense(2, -1)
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
if __name__ == "__main__":
    unittest.main()