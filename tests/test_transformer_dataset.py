import unittest
from unittest.mock import patch
from jarvis.ai.transformer_dataset import TransformerDataset
class FakeVocabulary:
    def __len__(self):
        return 256
    def encode(self, text, add_bos=False, add_eos=False):
        ids = [ord(char) for char in text]
        if add_bos:
            ids.insert(0, 1)
        if add_eos:
            ids.append(2)
        return ids
class FakeDataTypeManager:
    storage = {}
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        return False
    def create_object(self, type_name, data):
        self.storage[(type_name, data["name"])] = dict(data)
    def get_object(self, type_name, identifier):
        return self.storage.get((type_name, identifier))
class TestTransformerDataset(unittest.TestCase):
    def setUp(self):
        self.vocabulary = FakeVocabulary()
        FakeDataTypeManager.storage = {}
    def test_build_single_text(self):
        dataset = TransformerDataset(self.vocabulary, max_length=4)
        dataset.build("abcdef")
        self.assertTrue(len(dataset) > 0)
        self.assertTrue(all(len(sequence) <= 5 for sequence in dataset))
    def test_build_multiple_texts(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build(["abc", "def"])
        self.assertEqual(len(dataset), 2)
    def test_blocks_preserve_next_token_overlap(self):
        dataset = TransformerDataset(self.vocabulary, max_length=3)
        dataset.build("abcdef")
        self.assertEqual(dataset[0][-1], dataset[1][0])
    def test_custom_stride(self):
        dataset = TransformerDataset(self.vocabulary, max_length=4, stride=2)
        dataset.build("abcdefgh")
        self.assertEqual(dataset[0][2:], dataset[1][:3])
    def test_add_bos_and_eos(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build("abc")
        self.assertEqual(dataset[0][0], 1)
        self.assertEqual(dataset[0][-1], 2)
    def test_disable_special_tokens(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8, add_bos=False, add_eos=False)
        dataset.build("abc")
        self.assertEqual(dataset[0], [ord("a"), ord("b"), ord("c")])
    def test_empty_text_collection(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build([])
        self.assertEqual(len(dataset), 0)
    def test_empty_text(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build("")
        self.assertEqual(dataset[0], [1, 2])
    def test_to_list_returns_copy(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build("abc")
        result = dataset.to_list()
        result[0].append(999)
        self.assertNotIn(999, dataset[0])
    def test_rejects_invalid_max_length(self):
        with self.assertRaises(ValueError):
            TransformerDataset(self.vocabulary, max_length=0)
    def test_rejects_invalid_stride(self):
        with self.assertRaises(ValueError):
            TransformerDataset(self.vocabulary, max_length=4, stride=5)
    def test_rejects_invalid_texts(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        with self.assertRaises(TypeError):
            dataset.build(["texto", 123])
    def test_rejects_invalid_vocabulary(self):
        with self.assertRaises(TypeError):
            TransformerDataset(object(), max_length=8)
    @patch("jarvis.ai.transformer_dataset.DataTypeManager", FakeDataTypeManager)
    def test_save_dataset(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build("hola")
        dataset.save("prueba", "vocabulario")
        stored = FakeDataTypeManager.storage[("transformer_datasets", "prueba")]
        self.assertEqual(stored["name"], "prueba")
        self.assertEqual(stored["vocabulary_name"], "vocabulario")
        self.assertEqual(stored["sequence_count"], len(dataset))
    @patch("jarvis.ai.transformer_dataset.DataTypeManager", FakeDataTypeManager)
    def test_load_dataset(self):
        original = TransformerDataset(self.vocabulary, max_length=8)
        original.build("hola mundo")
        original.save("prueba", "vocabulario")
        loaded = TransformerDataset.load("prueba", self.vocabulary)
        self.assertEqual(loaded.to_list(), original.to_list())
        self.assertEqual(loaded.max_length, original.max_length)
        self.assertEqual(loaded.vocabulary_name, "vocabulario")
    @patch("jarvis.ai.transformer_dataset.DataTypeManager", FakeDataTypeManager)
    def test_load_rejects_missing_dataset(self):
        with self.assertRaises(ValueError):
            TransformerDataset.load("inexistente", self.vocabulary)
    @patch("jarvis.ai.transformer_dataset.DataTypeManager", FakeDataTypeManager)
    def test_load_rejects_different_vocabulary_size(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        dataset.build("hola")
        dataset.save("prueba", "vocabulario")
        with self.assertRaises(ValueError):
            TransformerDataset.load("prueba", FakeVocabularyDifferentSize())
    @patch("jarvis.ai.transformer_dataset.DataTypeManager", FakeDataTypeManager)
    def test_save_rejects_empty_name(self):
        dataset = TransformerDataset(self.vocabulary, max_length=8)
        with self.assertRaises(ValueError):
            dataset.save("", "vocabulario")
class FakeVocabularyDifferentSize(FakeVocabulary):
    def __len__(self):
        return 128
if __name__ == "__main__":
    unittest.main()