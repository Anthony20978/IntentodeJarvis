import unittest
from jarvis.ai.learning import IntentClassifier
from jarvis.ai.neural import NeuralNetwork
from jarvis.ai.learning import train_network
class TestLearning(unittest.TestCase):
    def test_training_reduces_loss(self):
        network = NeuralNetwork([1, 1], seed=42)
        history = train_network(
            network,
            inputs=[[0.0], [1.0]],
            targets=[[0.0], [1.0]],
            epochs=100,
            learning_rate=0.5,
        )
        self.assertLess(history[-1], history[0])
    def test_training_returns_history(self):
        network = NeuralNetwork([1, 1], seed=42)
        history = train_network(
            network,
            inputs=[[0.0]],
            targets=[[1.0]],
            epochs=5,
        )
        self.assertEqual(len(history), 5)
    def test_invalid_network(self):
        with self.assertRaises(TypeError):
            train_network(None, [[0.0]], [[1.0]])
    def test_invalid_epochs(self):
        network = NeuralNetwork([1, 1])
        with self.assertRaises(ValueError):
            train_network(network, [[0.0]], [[1.0]], epochs=0)
    def test_invalid_learning_rate(self):
        network = NeuralNetwork([1, 1])
        with self.assertRaises(ValueError):
            train_network(
                network, [[0.0]], [[1.0]], learning_rate=0
            )
    def test_mismatched_dataset_size(self):
        network = NeuralNetwork([1, 1])
        with self.assertRaises(ValueError):
            train_network(network, [[0.0], [1.0]], [[1.0]])
    def test_invalid_dimensions(self):
        network = NeuralNetwork([2, 1])
        with self.assertRaises(ValueError):
            train_network(network, [[0.0]], [[1.0]])
        with self.assertRaises(ValueError):
            train_network(network, [[0.0, 1.0]], [[1.0, 2.0]])
    def test_non_finite_values(self):
        network = NeuralNetwork([1, 1])
        with self.assertRaises(ValueError):
            train_network(network, [[float("inf")]], [[1.0]])
    def test_classifier_requires_examples(self):
        classifier = IntentClassifier()
        with self.assertRaises(ValueError):
            classifier.train()
    def test_classifier_requires_multiple_intents(self):
        classifier = IntentClassifier()
        classifier.add_example("Hola Jarvis", "greeting")
        with self.assertRaises(ValueError):
            classifier.train()
    def test_classifier_rejects_empty_examples(self):
        classifier = IntentClassifier()
        with self.assertRaises(ValueError):
            classifier.add_example("", "greeting")
    def test_classifier_training(self):
        classifier = IntentClassifier(seed=42)
        classifier.add_example("Hola Jarvis", "greeting")
        classifier.add_example("Buenos días", "greeting")
        classifier.add_example("Investiga el clima", "research")
        classifier.add_example("Busca información", "research")
        history = classifier.train(epochs=100, learning_rate=0.3)
        self.assertEqual(len(history), 100)
        self.assertIsNotNone(classifier.network)
    def test_classifier_prediction(self):
        classifier = IntentClassifier(seed=42)
        classifier.add_example("Hola Jarvis", "greeting")
        classifier.add_example("Buenos días", "greeting")
        classifier.add_example("Investiga el clima", "research")
        classifier.add_example("Busca información", "research")
        classifier.train(epochs=100, learning_rate=0.3)
        intent, confidence = classifier.predict("Hola Jarvis")
        self.assertIn(intent, classifier.labels)
        self.assertGreaterEqual(confidence, 0.0)
        self.assertLessEqual(confidence, 1.0)
    def test_classifier_requires_training_before_prediction(self):
        classifier = IntentClassifier()
        with self.assertRaises(RuntimeError):
            classifier.predict("Hola Jarvis")
if __name__ == "__main__":
    unittest.main()