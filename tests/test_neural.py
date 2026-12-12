import math
import unittest
from jarvis.ai.neural import NeuralNetwork
class TestNeuralNetwork(unittest.TestCase):
    def test_network_creation(self):
        network = NeuralNetwork([2, 3, 1], seed=42)
        self.assertIsInstance(network, NeuralNetwork)
    def test_prediction_output_size(self):
        network = NeuralNetwork([2, 3, 1], seed=42)
        result = network.predict([0.5, 0.8])
        self.assertEqual(len(result), 1)
    def test_default_sigmoid_range(self):
        network = NeuralNetwork([2, 3, 2], seed=42)
        result = network.predict([0.5, 0.8])
        for value in result:
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)
    def test_reproducible_with_seed(self):
        network_a = NeuralNetwork([2, 3, 1], seed=42)
        network_b = NeuralNetwork([2, 3, 1], seed=42)
        result_a = network_a.predict([0.5, 0.8])
        result_b = network_b.predict([0.5, 0.8])
        self.assertEqual(result_a, result_b)
    def test_invalid_layer_sizes(self):
        with self.assertRaises(ValueError):
            NeuralNetwork([3])
        with self.assertRaises(ValueError):
            NeuralNetwork([2, 0, 1])
    def test_invalid_activation(self):
        with self.assertRaises(ValueError):
            NeuralNetwork([2, 1], activations=["invalid"])
    def test_invalid_input_size(self):
        network = NeuralNetwork([2, 3, 1])
        with self.assertRaises(ValueError):
            network.predict([0.5])
    def test_invalid_input_values(self):
        network = NeuralNetwork([2, 1])
        with self.assertRaises((TypeError, ValueError)):
            network.predict([0.5, "texto"])
        with self.assertRaises((TypeError, ValueError)):
            network.predict([0.5, math.inf])
    def test_predict_class_returns_highest_output_index(self):
        network = NeuralNetwork([2, 3], seed=42)
        network.predict = lambda inputs: [0.1, 0.8, 0.3]
        self.assertEqual(network.predict_class([0.5, 0.2]), 1)
    def test_predict_class_requires_multiple_outputs(self):
        network = NeuralNetwork([2, 1], seed=42)
        with self.assertRaises(ValueError):
            network.predict_class([0.5, 0.2])
    def test_predict_class_uses_network_prediction(self):
        network = NeuralNetwork([2, 3], seed=42)
        expected = network.predict([0.5, 0.8])
        result = network.predict_class([0.5, 0.8])
        self.assertEqual(
            result,
            expected.index(max(expected)),
        )
if __name__ == "__main__":
    unittest.main()