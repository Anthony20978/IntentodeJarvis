import tempfile
import unittest
from jarvis.ai.transformer_training import TransformerTrainer
from types import SimpleNamespace
from unittest.mock import patch
from jarvis.ai.tensor import Tensor
from jarvis.ai.optimizers import SGD, Momentum, Adam
from jarvis.ai.transformer_checkpoint import save_checkpoint, load_checkpoint
class FakeModel:
    def __init__(self):
        self.vocab_size = 10
        self.embedding_dim = 4
        self.max_length = 8
        self.blocks = [
            SimpleNamespace(
                attention=SimpleNamespace(num_heads=2),
                feed_forward=SimpleNamespace(
                    first=SimpleNamespace(output_size=6)
                ),
            )
        ]
        self.parameters = {
            "embedding.weights": Tensor([0.1, 0.2, 0.3, 0.4], shape=(2, 2)),
            "output.bias": Tensor([0.5, 0.6], shape=(2,)),
        }
    def named_parameters(self):
        return self.parameters
class FakeTrainer:
    def __init__(self, model):
        self.model = model
        self.optimizers = {
            "embedding.weights": Adam(),
            "output.bias": Momentum(),
        }
        self.history = []
class TestTransformerCheckpoint(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = f"{self.temp_dir.name}/test.db"
        self.patcher = patch("jarvis.datatypes.DATABASE_PATH", self.db_path)
        self.patcher.start()
        self.model = FakeModel()
        self.trainer = FakeTrainer(self.model)
    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()
    def populate_optimizer_states(self):
        for name, optimizer in self.trainer.optimizers.items():
            parameter = self.model.named_parameters()[name]
            gradients = Tensor([0.1] * parameter.size, shape=parameter.shape)
            optimizer.update(parameter, gradients)
    def test_save_and_load_restores_parameters(self):
        expected = {
            name: parameter.to_list()
            for name, parameter in self.model.named_parameters().items()
        }
        save_checkpoint(self.model, "test_model")
        for parameter in self.model.named_parameters().values():
            parameter.data[:] = 0.0
        load_checkpoint(self.model, "test_model")
        actual = {
            name: parameter.to_list()
            for name, parameter in self.model.named_parameters().items()
        }
        self.assertEqual(actual, expected)
    def test_save_and_load_restores_adam_state(self):
        optimizer = self.trainer.optimizers["embedding.weights"]
        optimizer.first_moment = Tensor(
            [0.01, 0.02, 0.03, 0.04],
            shape=(2, 2),
        )
        optimizer.second_moment = Tensor(
            [0.05, 0.06, 0.07, 0.08],
            shape=(2, 2),
        )
        expected_first = optimizer.first_moment.to_list()
        expected_second = optimizer.second_moment.to_list()
        save_checkpoint(
            self.model,
            "adam_state",
            trainer=self.trainer,
        )
        optimizer.first_moment.data[:] = 0.0
        optimizer.second_moment.data[:] = 0.0
        load_checkpoint(
            self.model,
            "adam_state",
            trainer=self.trainer,
        )
        self.assertEqual(
            optimizer.first_moment.to_list(),
            expected_first,
        )
        self.assertEqual(
            optimizer.second_moment.to_list(),
            expected_second,
        )
    def test_save_and_load_restores_momentum_state(self):
        self.populate_optimizer_states()
        optimizer = self.trainer.optimizers["output.bias"]
        expected_velocity = list(optimizer.velocity.data)
        save_checkpoint(self.model, "momentum_state", trainer=self.trainer)
        optimizer.velocity = None
        load_checkpoint(self.model, "momentum_state", trainer=self.trainer)
        self.assertEqual(
            optimizer.velocity.to_list(),
            [float(value) for value in expected_velocity],
        )
    def test_restores_training_history_and_epoch(self):
        self.trainer.history = [{"epoch": 1, "loss": 0.5, "validation_loss": None}]
        save_checkpoint(self.model, "history", trainer=self.trainer, epoch=1)
        self.trainer.history = []
        load_checkpoint(self.model, "history", trainer=self.trainer)
        self.assertEqual(self.trainer.history[0]["epoch"], 1)
        self.assertEqual(self.trainer.start_epoch, 1)
    def test_save_overwrites_existing_checkpoint(self):
        save_checkpoint(self.model, "test_model")
        self.model.parameters["output.bias"].data[:] = 0.8
        self.model.parameters["output.bias"].data[1] = 0.9
        save_checkpoint(self.model, "test_model")
        self.model.parameters["output.bias"].data[:] = 0.0
        load_checkpoint(self.model, "test_model")
        actual = self.model.parameters["output.bias"].to_list()
        self.assertAlmostEqual(actual[0], 0.8, places=6)
        self.assertAlmostEqual(actual[1], 0.9, places=6)
    def test_rejects_different_architecture(self):
        save_checkpoint(self.model, "test_model")
        other_model = FakeModel()
        other_model.max_length = 12
        with self.assertRaises(ValueError):
            load_checkpoint(other_model, "test_model")
    def test_rejects_missing_checkpoint(self):
        save_checkpoint(self.model, "existing")
        with self.assertRaises(ValueError):
            load_checkpoint(self.model, "missing")
    def test_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            save_checkpoint(self.model, "")
    def test_rejects_invalid_model(self):
        with self.assertRaises(TypeError):
            save_checkpoint(object(), "invalid")
    def test_rejects_trainer_from_another_model(self):
        other_model = FakeModel()
        other_trainer = FakeTrainer(other_model)
        with self.assertRaises(ValueError):
            save_checkpoint(self.model, "invalid", trainer=other_trainer)
if __name__ == "__main__":
    unittest.main()