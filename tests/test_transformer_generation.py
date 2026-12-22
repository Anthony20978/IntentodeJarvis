import unittest
from jarvis.ai.transformer_generation import TransformerGenerator
class FakeVocabulary:
    def __init__(self):
        self.tokens = {"<|bos|>": 0, "hola": 1, "mundo": 2, "<|end|>": 3}
    def encode(self, text, add_bos=False, add_eos=False):
        result = [self.tokens.get(word, 1) for word in text.split()]
        if add_bos:
            result.insert(0, self.tokens["<|bos|>"])
        if add_eos:
            result.append(self.tokens["<|end|>"])
        return result
    def decode(self, ids, skip_special_tokens=True):
        reverse = {value: key for key, value in self.tokens.items()}
        special = {"<|bos|>", "<|end|>"}
        words = [reverse.get(token_id, "<|unk|>") for token_id in ids]
        if skip_special_tokens:
            words = [word for word in words if word not in special]
        return " ".join(words)
    def token_to_id(self, token):
        return self.tokens[token]
class FakeModel:
    def __init__(self, logits=None):
        self.vocab_size = 4
        self.max_length = 3
        self.logits = logits or [0.0, 0.0, 10.0, -10.0]
        self.contexts = []
    def next_token_logits(self, token_ids):
        self.contexts.append(list(token_ids))
        return list(self.logits)
class TestTransformerGenerator(unittest.TestCase):
    def setUp(self):
        self.model = FakeModel()
        self.vocabulary = FakeVocabulary()
        self.generator = TransformerGenerator(self.model, self.vocabulary, seed=42)
    def test_generate_ids_greedy(self):
        result = self.generator.generate_ids("hola", max_new_tokens=2, temperature=0)
        self.assertEqual(result, [1, 2, 2])
    def test_generate_decodes_text(self):
        result = self.generator.generate("hola", max_new_tokens=1, temperature=0)
        self.assertEqual(result, "hola mundo")
    def test_add_bos(self):
        result = self.generator.generate_ids("hola", max_new_tokens=0, add_bos=True)
        self.assertEqual(result, [0, 1])
    def test_accepts_token_ids(self):
        result = self.generator.generate_ids([1], max_new_tokens=1, temperature=0)
        self.assertEqual(result, [1, 2])
    def test_context_is_truncated(self):
        self.generator.generate_ids([0, 1, 2], max_new_tokens=1, temperature=0)
        self.assertEqual(self.model.contexts[0], [0, 1, 2])
        self.generator.generate_ids([0, 1, 2], max_new_tokens=2, temperature=0)
        self.assertEqual(self.model.contexts[-1], [1, 2, 2])
    def test_stops_at_eos(self):
        model = FakeModel(logits=[0.0, 0.0, 0.0, 10.0])
        generator = TransformerGenerator(model, self.vocabulary, seed=42)
        result = generator.generate_ids("hola", max_new_tokens=5, temperature=0)
        self.assertEqual(result, [1, 3])
    def test_can_disable_eos_stopping(self):
        model = FakeModel(logits=[0.0, 0.0, 0.0, 10.0])
        generator = TransformerGenerator(model, self.vocabulary, seed=42)
        result = generator.generate_ids("hola", max_new_tokens=2, temperature=0, stop_at_eos=False)
        self.assertEqual(result, [1, 3, 3])
    def test_zero_new_tokens(self):
        result = self.generator.generate_ids("hola", max_new_tokens=0)
        self.assertEqual(result, [1])
    def test_invalid_max_new_tokens(self):
        with self.assertRaises(ValueError):
            self.generator.generate_ids("hola", max_new_tokens=-1)
    def test_invalid_temperature(self):
        with self.assertRaises(ValueError):
            self.generator.generate_ids("hola", temperature=-1)
    def test_invalid_top_k(self):
        with self.assertRaises(ValueError):
            self.generator.generate_ids("hola", top_k=0)
    def test_invalid_top_p(self):
        with self.assertRaises(ValueError):
            self.generator.generate_ids("hola", top_p=0)
    def test_invalid_prompt_token(self):
        with self.assertRaises(ValueError):
            self.generator.generate_ids([10])
    def test_invalid_prompt_type(self):
        with self.assertRaises(TypeError):
            self.generator.generate_ids(123)
    def test_invalid_model(self):
        with self.assertRaises(TypeError):
            TransformerGenerator(object(), self.vocabulary)
if __name__ == "__main__":
    unittest.main()