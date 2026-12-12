import json
import unittest
from unittest.mock import patch
from jarvis.ai.vocabulary import Vocabulary
class FakeDataTypeManager:
    objects = {}
    def __init__(self, integration="core"):
        self.integration = integration
    def create_type(self, **kwargs):
        pass
    def create_object(self, type_name, data):
        self.objects[data["name"]] = data
    def get_object(self, type_name, identifier):
        return self.objects.get(identifier)
class TestVocabulary(unittest.TestCase):
    def setUp(self):
        FakeDataTypeManager.objects = {}
        self.manager_patch = patch("jarvis.ai.vocabulary.DataTypeManager", FakeDataTypeManager)
        self.manager_patch.start()
        self.addCleanup(self.manager_patch.stop)
        self.vocabulary = Vocabulary()
    def test_special_tokens_exist(self):
        self.assertIn("<|unk|>", self.vocabulary.token_to_id)
        self.assertIn("<|bos|>", self.vocabulary.token_to_id)
        self.assertIn("<|end|>", self.vocabulary.token_to_id)
    def test_special_tokens_have_stable_ids(self):
        original = self.vocabulary.token_to_id.copy()
        self.vocabulary.fit(["hola mundo"])
        for token, token_id in original.items():
            self.assertEqual(self.vocabulary.token_to_id[token], token_id)
    def test_fit_builds_vocabulary(self):
        self.vocabulary.fit(["Hola mundo", "Hola Jarvis"])
        self.assertIn("hola", self.vocabulary.token_to_id)
        self.assertIn("mundo", self.vocabulary.token_to_id)
        self.assertIn("jarvis", self.vocabulary.token_to_id)
    def test_fit_preserves_first_occurrence_order(self):
        self.vocabulary.fit(["perro gato perro", "pez"])
        tokens = self.vocabulary.id_to_token
        self.assertLess(tokens.index("perro"), tokens.index("gato"))
        self.assertLess(tokens.index("gato"), tokens.index("pez"))
    def test_encode(self):
        self.vocabulary.fit(["hola mundo"])
        expected = [self.vocabulary.token_to_id["hola"], self.vocabulary.token_to_id["mundo"]]
        self.assertEqual(self.vocabulary.encode("Hola mundo"), expected)
    def test_encode_unknown_token(self):
        self.vocabulary.fit(["hola mundo"])
        self.assertEqual(self.vocabulary.encode("desconocido"), [self.vocabulary.unk_id])
    def test_encode_with_bos_and_eos(self):
        self.vocabulary.fit(["hola"])
        ids = self.vocabulary.encode("hola", add_bos=True, add_eos=True)
        self.assertEqual(ids[0], self.vocabulary.token_to_id["<|bos|>"])
        self.assertEqual(ids[-1], self.vocabulary.token_to_id["<|end|>"])
    def test_decode(self):
        self.vocabulary.fit(["hola mundo"])
        ids = self.vocabulary.encode("hola mundo")
        self.assertEqual(self.vocabulary.decode(ids), "hola mundo")
    def test_decode_skips_special_tokens(self):
        self.vocabulary.fit(["hola"])
        ids = self.vocabulary.encode("hola", add_bos=True, add_eos=True)
        self.assertEqual(self.vocabulary.decode(ids), "hola")
    def test_decode_keeps_special_tokens_when_requested(self):
        self.vocabulary.fit(["hola"])
        ids = self.vocabulary.encode("hola", add_bos=True, add_eos=True)
        decoded = self.vocabulary.decode(ids, skip_special_tokens=False)
        self.assertIn("<|bos|>", decoded)
        self.assertIn("<|end|>", decoded)
    def test_min_frequency(self):
        self.vocabulary.fit(["hola hola mundo"], min_frequency=2)
        self.assertIn("hola", self.vocabulary.token_to_id)
        self.assertNotIn("mundo", self.vocabulary.token_to_id)
    def test_punctuation(self):
        self.vocabulary.fit(["Hola, mundo!"])
        ids = self.vocabulary.encode("Hola, mundo!")
        self.assertEqual(self.vocabulary.decode(ids), "hola, mundo!")
    def test_save_calls_datatype_manager(self):
        self.vocabulary.fit(["hola mundo"])
        self.vocabulary.save("base")
        self.assertIn("base", FakeDataTypeManager.objects)
        data = FakeDataTypeManager.objects["base"]
        self.assertEqual(data["name"], "base")
        self.assertEqual(data["tokens"], self.vocabulary.id_to_token)
        self.assertEqual(data["special_tokens"], self.vocabulary.special_tokens)
    def test_save_token_count(self):
        self.vocabulary.fit(["hola mundo"])
        self.vocabulary.save("base")
        data = FakeDataTypeManager.objects["base"]
        self.assertEqual(data["token_count"], len(self.vocabulary.id_to_token))
    def test_save_rejects_non_string_name(self):
        with self.assertRaises(ValueError):
            self.vocabulary.save(123)
    def test_load(self):
        self.vocabulary.fit(["hola mundo"])
        FakeDataTypeManager.objects["base"] = {
            "name": "base",
            "special_tokens": self.vocabulary.special_tokens,
            "tokens": self.vocabulary.id_to_token
        }
        loaded = Vocabulary.load("base")
        self.assertEqual(loaded.id_to_token, self.vocabulary.id_to_token)
        self.assertEqual(loaded.token_to_id, self.vocabulary.token_to_id)
    def test_load_unknown_vocabulary(self):
        with self.assertRaises(ValueError):
            Vocabulary.load("inexistente")
    def test_load_rejects_invalid_tokens(self):
        FakeDataTypeManager.objects["invalid"] = {
            "special_tokens": self.vocabulary.special_tokens,
            "tokens": "no es una lista"
        }
        with self.assertRaises(ValueError):
            Vocabulary.load("invalid")
    def test_load_rejects_duplicate_tokens(self):
        FakeDataTypeManager.objects["invalid"] = {
            "special_tokens": self.vocabulary.special_tokens,
            "tokens": self.vocabulary.special_tokens + ["hola", "hola"]
        }
        with self.assertRaises(ValueError):
            Vocabulary.load("invalid")
    def test_encode_rejects_non_string(self):
        with self.assertRaises(TypeError):
            self.vocabulary.encode(123)
    def test_fit_rejects_string_instead_of_collection(self):
        with self.assertRaises(TypeError):
            self.vocabulary.fit("hola mundo")
    def test_fit_rejects_invalid_frequency(self):
        with self.assertRaises(ValueError):
            self.vocabulary.fit(["hola"], min_frequency=0)
    def test_decode_rejects_invalid_id(self):
        with self.assertRaises(ValueError):
            self.vocabulary.decode([9999])
    def test_decode_rejects_non_integer_id(self):
        with self.assertRaises(TypeError):
            self.vocabulary.decode(["1"])
if __name__ == "__main__":
    unittest.main()