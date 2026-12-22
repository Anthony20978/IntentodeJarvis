import unittest
from unittest.mock import patch
from jarvis.ai.tensor import Tensor, get_device_manager, set_device_manager
from jarvis.ai.device import DeviceManager
class TestTensorDevice(unittest.TestCase):
    def setUp(self):
        self.original_manager = get_device_manager()
        set_device_manager(DeviceManager(device="cpu"))
    def tearDown(self):
        set_device_manager(self.original_manager)
    def test_addition_preserves_tensor_interface(self):
        result = Tensor([[1, 2], [3, 4]]) + Tensor([[5, 6], [7, 8]])
        self.assertEqual(result.to_list(), [[6.0, 8.0], [10.0, 12.0]])
    def test_scalar_multiplication(self):
        result = Tensor([1, 2, 3]) * 2
        self.assertEqual(result.to_list(), [2.0, 4.0, 6.0])
    def test_matrix_multiplication(self):
        left = Tensor([[1, 2], [3, 4]])
        right = Tensor([[5, 6], [7, 8]])
        result = left.matmul(right)
        self.assertEqual(result.shape, (2, 2))
        self.assertEqual(result.to_list(), [[19.0, 22.0], [43.0, 50.0]])
    def test_transpose(self):
        result = Tensor([[1, 2, 3], [4, 5, 6]]).transpose()
        self.assertEqual(result.shape, (3, 2))
        self.assertEqual(result.to_list(), [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]])
    def test_reshape(self):
        result = Tensor([1, 2, 3, 4]).reshape((2, 2))
        self.assertEqual(result.to_list(), [[1.0, 2.0], [3.0, 4.0]])
    def test_sum_and_mean(self):
        tensor = Tensor([1, 2, 3, 4])
        self.assertEqual(tensor.sum(), 10.0)
        self.assertEqual(tensor.mean(), 2.5)
    def test_device_manager_is_shared(self):
        self.assertIs(get_device_manager(), get_device_manager())
    def test_set_device_manager_rejects_invalid_value(self):
        with self.assertRaises(TypeError):
            set_device_manager("cpu")
    def test_matmul_rejects_incompatible_shapes(self):
        with self.assertRaises(ValueError):
            Tensor([[1, 2]]).matmul(Tensor([[1, 2]]))
if __name__ == "__main__":
    unittest.main()