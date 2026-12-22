import unittest
from jarvis.ai.tensor import Tensor, get_device_manager, set_device_manager
from jarvis.ai.device import DeviceManager
from jarvis.ai.optimizers import SGD, Momentum, Adam
class TestOptimizers(unittest.TestCase):
    def setUp(self):
        self.previous_manager = get_device_manager()
        set_device_manager(DeviceManager(device="cpu"))
    def tearDown(self):
        set_device_manager(self.previous_manager)
    def assertTensorAlmostEqual(self, tensor, expected, places=7):
        self.assertEqual(tensor.shape, Tensor(expected).shape)
        actual = tensor.to_list()
        for first, second in zip(actual, expected):
            self.assertAlmostEqual(first, second, places=places)
    def test_sgd_update(self):
        result = SGD(learning_rate=0.1).update(
            Tensor([1.0, 2.0]),
            Tensor([0.5, 1.0])
        )
        self.assertTensorAlmostEqual(result, [0.95, 1.9])
    def test_sgd_does_not_modify_original(self):
        parameters = Tensor([1.0, 2.0])
        gradients = Tensor([0.5, 1.0])
        SGD().update(parameters, gradients)
        self.assertTensorAlmostEqual(parameters, [1.0, 2.0])
    def test_momentum_update(self):
        optimizer = Momentum(learning_rate=0.1, momentum=0.9)
        first = optimizer.update(Tensor([1.0]), Tensor([0.5]))
        self.assertAlmostEqual(first.data[0], 0.95)
        second = optimizer.update(first, Tensor([0.5]))
        self.assertAlmostEqual(second.data[0], 0.855)
    def test_momentum_accumulates_velocity(self):
        optimizer = Momentum()
        optimizer.update(Tensor([1.0]), Tensor([1.0]))
        self.assertAlmostEqual(optimizer.velocity.data[0], 1.0)
        optimizer.update(Tensor([1.0]), Tensor([2.0]))
        self.assertAlmostEqual(optimizer.velocity.data[0], 2.9)
    def test_adam_update(self):
        result = Adam(learning_rate=0.001).update(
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
    def test_adam_multiple_parameters(self):
        optimizer = Adam()
        result = optimizer.update(
            Tensor([1.0, 2.0]),
            Tensor([0.5, 1.0])
        )
        self.assertTensorAlmostEqual(result, [0.999, 1.999])
    def test_rejects_shape_mismatch(self):
        with self.assertRaises(ValueError):
            SGD().update(Tensor([1.0]), Tensor([1.0, 2.0]))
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
    def test_adam_invalid_beta(self):
        for name in ("beta1", "beta2"):
            for value in (-0.1, 1, float("nan"), True):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(ValueError):
                        Adam(**{name: value})
    def test_adam_invalid_epsilon(self):
        for value in (0, -1, float("inf"), float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Adam(epsilon=value)
if __name__ == "__main__":
    unittest.main()