import unittest
import math
from jarvis.ai.tensor import Tensor
from jarvis.ai.transformer import TransformerLanguageModel
from jarvis.ai.transformer_training import TransformerTrainer
class FakeVocabulary:
    def __len__(self):
        return 12
    def encode(self, text, add_bos=False, add_eos=False):
        return [1, 2, 3, 4]
class TestTransformerTrainer(unittest.TestCase):
    def create_model(self):
        return TransformerLanguageModel(vocab_size=12, embedding_dim=4, num_heads=2, hidden_dim=8, num_layers=1, max_length=8, seed=42)
    def create_dataset(self):
        return [[1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]]
    def test_train_batch_updates_parameters(self):
        model = self.create_model()
        trainer = TransformerTrainer(model, optimizer="sgd", learning_rate=0.01)
        before = {name: list(value.data) for name, value in model.named_parameters().items()}
        loss = trainer.train_batch(self.create_dataset()[:2])
        after = model.named_parameters()
        self.assertIsInstance(loss, float)
        self.assertTrue(loss >= 0)
        self.assertTrue(any(before[name] != after[name].data for name in before))
    def test_fit_returns_epoch_history(self):
        model = self.create_model()
        trainer = TransformerTrainer(model, optimizer="adam", learning_rate=0.001, seed=42)
        history = trainer.fit(self.create_dataset(), epochs=3, batch_size=2)
        self.assertEqual(len(history), 3)
        self.assertEqual([record["epoch"] for record in history], [1, 2, 3])
        self.assertTrue(all(isinstance(record["loss"], float) for record in history))
        self.assertTrue(all(record["validation_loss"] is None for record in history))
    def test_fit_with_validation_data(self):
        model = self.create_model()
        trainer = TransformerTrainer(model)
        history = trainer.fit(self.create_dataset(), epochs=2, batch_size=2, validation_data=[[1, 2, 3]])
        self.assertTrue(all(isinstance(record["validation_loss"], float) for record in history))
    def test_evaluate_does_not_update_parameters(self):
        model = self.create_model()
        trainer = TransformerTrainer(model)
        dataset = self.create_dataset()
        previous_parameters = {
            name: value.to_list()
            for name, value in model.named_parameters().items()
        }
        trainer.evaluate(dataset)
        current_parameters = model.named_parameters()
        for name, previous in previous_parameters.items():
            self.assertEqual(current_parameters[name].to_list(), previous)
    def test_train_batch_rejects_short_sequence(self):
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.train_batch([[1]])
    def test_train_batch_rejects_invalid_token(self):
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.train_batch([[1, 20]])
    def test_fit_rejects_invalid_epochs(self):
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.fit(self.create_dataset(), epochs=0)
    def test_fit_rejects_invalid_batch_size(self):
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.fit(self.create_dataset(), batch_size=0)
    def test_rejects_unknown_optimizer(self):
        with self.assertRaises(ValueError):
            TransformerTrainer(self.create_model(), optimizer="unknown")
    def create_transformer_dataset(self, max_length=4):
        from jarvis.ai.transformer_dataset import TransformerDataset
        dataset = TransformerDataset(
            vocabulary=FakeVocabulary(),
            max_length=max_length,
            add_bos=False,
            add_eos=False,
        )
        dataset.build(["texto", "otro"])
        return dataset
    def test_fit_accepts_transformer_dataset(self):
        trainer = TransformerTrainer(self.create_model())
        dataset = self.create_transformer_dataset()
        history = trainer.fit(dataset, epochs=2, batch_size=2)
        self.assertEqual(len(history), 2)
        self.assertTrue(all(isinstance(record["loss"], float) for record in history))
    def test_train_batch_accepts_transformer_dataset(self):
        trainer = TransformerTrainer(self.create_model())
        dataset = self.create_transformer_dataset()
        loss = trainer.train_batch(dataset)
        self.assertIsInstance(loss, float)
    def test_evaluate_accepts_transformer_dataset(self):
        trainer = TransformerTrainer(self.create_model())
        dataset = self.create_transformer_dataset()
        loss = trainer.evaluate(dataset)
        self.assertIsInstance(loss, float)
    def test_rejects_incompatible_vocabulary(self):
        class OtherVocabulary:
            def __len__(self):
                return 10
            def encode(self, text, add_bos=False, add_eos=False):
                return [1, 2, 3]
        from jarvis.ai.transformer_dataset import TransformerDataset
        dataset = TransformerDataset(
            vocabulary=OtherVocabulary(),
            max_length=4,
            add_bos=False,
            add_eos=False,
        )
        dataset.build("texto")
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.fit(dataset)
    def test_rejects_dataset_max_length_exceeding_model(self):
        dataset = self.create_transformer_dataset(max_length=9)
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.fit(dataset)
    def test_fit_resumes_from_start_epoch(self):
        trainer = TransformerTrainer(self.create_model())
        trainer.start_epoch = 5
        history = trainer.fit(self.create_dataset(), epochs=2)
        self.assertEqual([record["epoch"] for record in history], [6, 7])
        self.assertEqual(trainer.start_epoch, 7)
    def test_fit_preserves_previous_history(self):
        trainer = TransformerTrainer(self.create_model())
        trainer.history = [{"epoch": 1, "loss": 0.5, "validation_loss": None}]
        trainer.start_epoch = 1
        history = trainer.fit(self.create_dataset(), epochs=1)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["epoch"], 1)
        self.assertEqual(history[1]["epoch"], 2)
    def test_fit_saves_automatic_checkpoints(self):
        from unittest.mock import patch
        trainer = TransformerTrainer(self.create_model())
        with patch("jarvis.ai.transformer_checkpoint.save_checkpoint") as save:
            trainer.fit(
                self.create_dataset(),
                epochs=4,
                checkpoint_name="test_model",
                checkpoint_every=2,
            )
        self.assertEqual(save.call_count, 2)
        self.assertEqual(save.call_args_list[0].kwargs["epoch"], 2)
        self.assertEqual(save.call_args_list[1].kwargs["epoch"], 4)
    def test_fit_rejects_invalid_checkpoint_interval(self):
        trainer = TransformerTrainer(self.create_model())
        with self.assertRaises(ValueError):
            trainer.fit(self.create_dataset(), checkpoint_every=0)
    def test_gradient_clipping_limits_global_norm(self):
        from unittest.mock import patch
        model = self.create_model()
        trainer = TransformerTrainer(
            model,
            optimizer="sgd",
            learning_rate=0.01,
            max_grad_norm=0.01,
        )
        captured = {}
        def capture_gradients(optimizers):
            squared_norm = 0.0
            for _, owner, _, gradient_attribute in model._parameter_bindings():
                gradient = getattr(owner, gradient_attribute)
                squared_norm += sum(value * value for value in gradient.data)
            captured["norm"] = math.sqrt(squared_norm)
        with patch.object(model, "apply_gradients", side_effect=capture_gradients):
            trainer.train_batch(self.create_dataset()[:2])
        self.assertLessEqual(captured["norm"], 0.010000001)
    def test_gradient_clipping_can_be_disabled(self):
        trainer = TransformerTrainer(self.create_model())
        self.assertIsNone(trainer.max_grad_norm)
    def test_gradient_clipping_rejects_invalid_limit(self):
        for value in (0, -1, float("inf"), float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    TransformerTrainer(self.create_model(), max_grad_norm=value)
    def test_gradient_clipping_accepts_positive_limit(self):
        trainer = TransformerTrainer(self.create_model(), max_grad_norm=1.5)
        self.assertEqual(trainer.max_grad_norm, 1.5)
if __name__ == "__main__":
    unittest.main()