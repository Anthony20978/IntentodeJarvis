import unittest
from jarvis.ai.vectorizer import TextVectorizer
class TestTextVectorizer(unittest.TestCase):
    def test_build_vocabulary(self):
        vectorizer = TextVectorizer()
        vectorizer.fit(["hola jarvis", "hola mundo"])
        self.assertEqual(
            set(vectorizer.vocabulary),
            {"hola", "jarvis", "mundo"},
        )
    def test_transform(self):
        vectorizer = TextVectorizer()
        vectorizer.fit(["hola mundo", "hola jarvis"])
        result = vectorizer.transform("hola hola mundo")
        self.assertEqual(result[vectorizer.vocabulary["hola"]], 2)
        self.assertEqual(result[vectorizer.vocabulary["mundo"]], 1)
        self.assertEqual(result[vectorizer.vocabulary["jarvis"]], 0)
    def test_preserves_enye(self):
        vectorizer = TextVectorizer()
        vectorizer.fit(["niño nino"])
        self.assertIn("niño", vectorizer.vocabulary)
        self.assertIn("nino", vectorizer.vocabulary)
        self.assertNotEqual(
            vectorizer.vocabulary["niño"],
            vectorizer.vocabulary["nino"],
        )
    def test_unknown_words_are_ignored(self):
        vectorizer = TextVectorizer()
        vectorizer.fit(["hola mundo"])
        self.assertEqual(
            sum(vectorizer.transform("palabra desconocida")),
            0,
        )
    def test_fit_transform(self):
        vectorizer = TextVectorizer()
        result = vectorizer.fit_transform([
            "hola mundo",
            "hola jarvis",
        ])
        self.assertEqual(len(result), 2)
        self.assertEqual(len(result[0]), 3)
    def test_transform_without_vocabulary(self):
        vectorizer = TextVectorizer()
        with self.assertRaises(RuntimeError):
            vectorizer.transform("hola")
    def test_invalid_input(self):
        vectorizer = TextVectorizer()
        with self.assertRaises(TypeError):
            vectorizer.fit("hola")
        with self.assertRaises(TypeError):
            vectorizer.transform(123)
if __name__ == "__main__":
    unittest.main()