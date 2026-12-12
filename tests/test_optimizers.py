import unittest
from jarvis.ai.tensor import Tensor
from jarvis.ai.optimizers import SGD, Momentum, Adam
class TestOptimizers(unittest.TestCase):
    def test_sgd_update(self):
        optimizer = SGD(learning_rate=0.1)
        result = optimizer.update(
            Tensor([1.0, 2.0]),
            Tensor([0.5, 1.0])
        )
        self.assertEqual(result.data, [0.95, 1.9])
    def test_sgd_does_not_modify_original(self):
        parameters = Tensor([1.0, 2.0])
        gradients = Tensor([0.5, 1.0])
        SGD().update(parameters, gradients)
        self.assertEqual(parameters.data, [1.0, 2.0])
    def test_momentum_update(self):
        optimizer = Momentum(learning_rate=0.1, momentum=0.9)
        first = optimizer.update(
            Tensor([1.0]),
            Tensor([0.5])
        )
        self.assertAlmostEqual(first.data[0], 0.95)
        second = optimizer.update(
            first,
            Tensor([0.5])
        )
        self.assertAlmostEqual(second.data[0], 0.855)
    def test_momentum_accumulates_velocity(self):
        optimizer = Momentum()
        optimizer.update(Tensor([1.0]), Tensor([1.0]))
        self.assertAlmostEqual(optimizer.velocity.data[0], 1.0)
        optimizer.update(Tensor([1.0]), Tensor([2.0]))
        self.assertAlmostEqual(optimizer.velocity.data[0], 2.9)
    def test_adam_update(self):
        optimizer = Adam(learning_rate=0.001)
        result = optimizer.update(
            Tensor([1.0]),
            Tensor([0.5])
        )
        self.assertAlmostEqual(result.data[0], 0.999)
    def test_adam_tracks_steps(self):
        optimizer = Adam()
        parameters = Tensor([1.0])
        gradients = Tensor([0.5])
        optimizer.update(parameters, gradients)
        optimizer.update(parameters, gradients)
        self.assertEqual(optimizer.step_count, 2)
    def test_adam_tracks_moments(self):
        optimizer = Adam()
        optimizer.update(Tensor([1.0]), Tensor([0.5]))
        self.assertAlmostEqual(optimizer.first_moment.data[0], 0.05)
        self.assertAlmostEqual(optimizer.second_moment.data[0], 0.00025)
    def test_rejects_shape_mismatch(self):
        optimizer = SGD()
        with self.assertRaises(ValueError):
            optimizer.update(Tensor([1.0]), Tensor([1.0, 2.0]))
    def test_rejects_empty_tensors(self):
        with self.assertRaises(ValueError):
            SGD().update(Tensor([]), Tensor([]))
    def test_rejects_invalid_learning_rate(self):
        for value in (0, -1, float("inf"), float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    SGD(learning_rate=value)
    def test_rejects_invalid_momentum(self):
        for value in (-0.1, 1, float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Momentum(momentum=value)
    def test_rejects_changed_parameter_shape(self):
        optimizer = Momentum()
        optimizer.update(Tensor([1.0]), Tensor([0.5]))
        with self.assertRaises(ValueError):
            optimizer.update(Tensor([[1.0]]), Tensor([[0.5]]))
    def test_adam_rejects_changed_parameter_shape(self):
        optimizer = Adam()
        optimizer.update(Tensor([1.0]), Tensor([0.5]))
        with self.assertRaises(ValueError):
            optimizer.update(Tensor([[1.0]]), Tensor([[0.5]]))
if __name__ == "__main__":
    unittest.main()