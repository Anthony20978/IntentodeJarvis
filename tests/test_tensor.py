import unittest
from jarvis.ai.tensor import Tensor
class TestTensor(unittest.TestCase):
    def test_vector_creation(self):
        tensor = Tensor([1, 2, 3])
        self.assertEqual(tensor.shape, (3,))
        self.assertEqual(tensor.ndim, 1)
        self.assertEqual(tensor.size, 3)
    def test_matrix_creation(self):
        tensor = Tensor([[1, 2], [3, 4]])
        self.assertEqual(tensor.shape, (2, 2))
        self.assertEqual(tensor.to_list(), [[1.0, 2.0], [3.0, 4.0]])
    def test_rejects_irregular_data(self):
        with self.assertRaises(ValueError):
            Tensor([[1, 2], [3]])
    def test_rejects_non_numeric_data(self):
        with self.assertRaises(TypeError):
            Tensor([1, "hola"])
    def test_zeros(self):
        self.assertEqual(Tensor.zeros((2, 2)).to_list(), [[0.0, 0.0], [0.0, 0.0]])
    def test_ones(self):
        self.assertEqual(Tensor.ones((2,)).to_list(), [1.0, 1.0])
    def test_addition(self):
        result = Tensor([1, 2]) + Tensor([3, 4])
        self.assertEqual(result.to_list(), [4.0, 6.0])
    def test_scalar_multiplication(self):
        result = Tensor([1, 2]) * 3
        self.assertEqual(result.to_list(), [3.0, 6.0])
    def test_subtraction(self):
        result = Tensor([5, 8]) - Tensor([2, 3])
        self.assertEqual(result.to_list(), [3.0, 5.0])
    def test_division(self):
        result = Tensor([4, 8]) / 2
        self.assertEqual(result.to_list(), [2.0, 4.0])
    def test_shape_mismatch(self):
        with self.assertRaises(ValueError):
            Tensor([1, 2]) + Tensor([1, 2, 3])
    def test_map(self):
        result = Tensor([1, 2, 3]).map(lambda x: x * x)
        self.assertEqual(result.to_list(), [1.0, 4.0, 9.0])
    def test_matrix_multiplication(self):
        a = Tensor([[1, 2], [3, 4]])
        b = Tensor([[5, 6], [7, 8]])
        self.assertEqual(
            a.matmul(b).to_list(),
            [[19.0, 22.0], [43.0, 50.0]]
        )
    def test_matrix_multiplication_with_different_shapes(self):
        a = Tensor([[1, 2, 3], [4, 5, 6]])
        b = Tensor([[1, 2], [3, 4], [5, 6]])
        self.assertEqual(
            a.matmul(b).shape,
            (2, 2)
        )
    def test_matrix_multiplication_rejects_invalid_shapes(self):
        with self.assertRaises(ValueError):
            Tensor([[1, 2]]).matmul(Tensor([[1, 2]]))
    def test_transpose(self):
        tensor = Tensor([[1, 2, 3], [4, 5, 6]])
        self.assertEqual(
            tensor.transpose().to_list(),
            [[1.0, 4.0], [2.0, 5.0], [3.0, 6.0]]
        )
    def test_reshape(self):
        tensor = Tensor([1, 2, 3, 4])
        reshaped = tensor.reshape((2, 2))
        self.assertEqual(reshaped.to_list(), [[1.0, 2.0], [3.0, 4.0]])
    def test_reshape_rejects_incompatible_shape(self):
        with self.assertRaises(ValueError):
            Tensor([1, 2, 3]).reshape((2, 2))
    def test_sum_and_mean(self):
        tensor = Tensor([1, 2, 3, 4])
        self.assertEqual(tensor.sum(), 10.0)
        self.assertEqual(tensor.mean(), 2.5)
    def test_mean_rejects_empty_tensor(self):
        with self.assertRaises(ValueError):
            Tensor([]).mean()
    def test_transpose_rejects_vector(self):
        with self.assertRaises(ValueError):
            Tensor([1, 2]).transpose()
if __name__ == "__main__":
    unittest.main()