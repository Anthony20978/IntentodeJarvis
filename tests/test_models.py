import unittest
from jarvis.ai.tensor import Tensor
from jarvis.ai.layers import Dense
from jarvis.ai.models import Sequential
class TestSequential(unittest.TestCase):
    def create_model(self):
        model = Sequential([
            Dense(2, 3, activation="relu", seed=1),
            Dense(3, 1, activation="none", seed=2),
        ])
        model.compile(
            loss="mse",
            optimizer="sgd",
            learning_rate=0.01,
        )
        return model
    def test_create_model(self):
        model = self.create_model()
        self.assertEqual(len(model.layers), 2)
        self.assertEqual(model.layers[0].output_size, 3)
        self.assertEqual(model.layers[1].input_size, 3)
    def test_add_layer(self):
        model = Sequential()
        model.add(Dense(2, 3))
        model.add(Dense(3, 1))
        self.assertEqual(len(model.layers), 2)
    def test_reject_incompatible_layers(self):
        model = Sequential()
        model.add(Dense(2, 3))
        with self.assertRaises(ValueError):
            model.add(Dense(4, 1))
    def test_reject_non_dense_layer(self):
        model = Sequential()
        with self.assertRaises(TypeError):
            model.add("no es una capa")
    def test_forward(self):
        model = self.create_model()
        inputs = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        predictions = model.forward(inputs)
        self.assertEqual(predictions.shape, (2, 1))
    def test_predict(self):
        model = self.create_model()
        inputs = Tensor([1, 2], shape=(1, 2))
        predictions = model.predict(inputs)
        self.assertEqual(predictions.shape, (1, 1))
    def test_train_step(self):
        model = self.create_model()
        inputs = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        targets = Tensor(
            [1, 2],
            shape=(2, 1),
        )
        loss = model.train_step(inputs, targets)
        self.assertIsInstance(loss, float)
        self.assertGreaterEqual(loss, 0)
        for layer in model.layers:
            self.assertIsNotNone(layer.weight_gradients)
            self.assertIsNotNone(layer.bias_gradients)
    def test_fit(self):
        model = self.create_model()
        inputs = Tensor(
            [1, 2, 3, 4, 5, 6],
            shape=(3, 2),
        )
        targets = Tensor(
            [1, 2, 3],
            shape=(3, 1),
        )
        history = model.fit(
            inputs,
            targets,
            epochs=5,
            batch_size=2,
            seed=10,
        )
        self.assertEqual(len(history), 5)
        for loss in history:
            self.assertIsInstance(loss, float)
            self.assertGreaterEqual(loss, 0)
    def test_evaluate(self):
        model = self.create_model()
        inputs = Tensor([1, 2], shape=(1, 2))
        targets = Tensor([1], shape=(1, 1))
        loss = model.evaluate(inputs, targets)
        self.assertIsInstance(loss, float)
        self.assertGreaterEqual(loss, 0)
    def test_evaluate_does_not_update_parameters(self):
        model = self.create_model()
        inputs = Tensor([1, 2], shape=(1, 2))
        targets = Tensor([1], shape=(1, 1))
        previous_weights = [
            layer.weights.to_list()
            for layer in model.layers
        ]
        model.evaluate(inputs, targets)
        for layer, previous in zip(model.layers, previous_weights):
            self.assertEqual(layer.weights.to_list(), previous)
    def test_cross_entropy_model(self):
        model = Sequential([
            Dense(2, 3, activation="relu", seed=1),
            Dense(3, 3, activation="none", seed=2),
        ])
        model.compile(
            loss="cross_entropy",
            optimizer="adam",
            learning_rate=0.001,
        )
        inputs = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        targets = [0, 2]
        loss = model.train_step(inputs, targets)
        self.assertIsInstance(loss, float)
        self.assertGreaterEqual(loss, 0)
    def test_cross_entropy_requires_logits(self):
        model = Sequential([
            Dense(2, 3, activation="relu"),
        ])
        with self.assertRaises(ValueError):
            model.compile(loss="cross_entropy")
    def test_fit_rejects_wrong_target_count(self):
        model = self.create_model()
        inputs = Tensor(
            [1, 2, 3, 4],
            shape=(2, 2),
        )
        targets = Tensor([1], shape=(1, 1))
        with self.assertRaises(ValueError):
            model.fit(inputs, targets)
    def test_fit_with_batches(self):
        model = self.create_model()
        inputs = Tensor(
            [1, 2, 3, 4, 5, 6],
            shape=(3, 2),
        )
        targets = Tensor(
            [1, 2, 3],
            shape=(3, 1),
        )
        history = model.fit(
            inputs,
            targets,
            epochs=2,
            batch_size=1,
            shuffle=False,
        )
        self.assertEqual(len(history), 2)
    def test_compile_required(self):
        model = Sequential([Dense(2, 1)])
        inputs = Tensor([1, 2], shape=(1, 2))
        targets = Tensor([1], shape=(1, 1))
        with self.assertRaises(RuntimeError):
            model.train_step(inputs, targets)
    def test_state_dict(self):
        model = self.create_model()
        state = model.state_dict()
        self.assertEqual(state["format_version"], 1)
        self.assertEqual(len(state["layers"]), 2)
        self.assertEqual(
            state["layers"][0]["weights"],
            model.layers[0].weights.to_list(),
        )
    def test_load_state_dict(self):
        original = self.create_model()
        state = original.state_dict()
        restored = self.create_model()
        # Alteramos los parámetros para comprobar que se restauran.
        restored.layers[0].weights = Tensor.zeros((2, 3))
        restored.layers[0].bias = Tensor.ones((3,))
        restored.load_state_dict(state)
        self.assertEqual(
            restored.layers[0].weights.to_list(),
            original.layers[0].weights.to_list(),
        )
        self.assertEqual(
            restored.layers[0].bias.to_list(),
            original.layers[0].bias.to_list(),
        )
    def test_load_invalid_state(self):
        model = self.create_model()
        with self.assertRaises(ValueError):
            model.load_state_dict({"format_version": 99})
    def test_compile_with_momentum(self):
        model = self.create_model()
        model.compile(
            loss="mse",
            optimizer="momentum",
            learning_rate=0.01,
        )
        self.assertEqual(model.optimizer_name, "momentum")
    def test_compile_with_adam(self):
        model = self.create_model()
        model.compile(
            loss="mse",
            optimizer="adam",
        )
        self.assertEqual(model.optimizer_name, "adam")
    def test_add_layer_after_compile(self):
        model = Sequential([Dense(2, 3)])
        model.compile()
        model.add(Dense(3, 1))
        self.assertEqual(len(model.layers), 2)
        self.assertEqual(len(model._weight_optimizers), 2)
        self.assertEqual(len(model._bias_optimizers), 2)
if __name__ == "__main__":
    unittest.main()