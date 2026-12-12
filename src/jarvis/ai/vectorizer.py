from jarvis.ai.language import tokenize_for_model
class TextVectorizer:
    """Convierte textos en vectores numéricos usando un vocabulario propio."""
    def __init__(self):
        self.vocabulary: dict[str, int] = {}
    def fit(self, texts: list[str]) -> None:
        """Construye el vocabulario a partir de textos de entrenamiento."""
        if not isinstance(texts, list):
            raise TypeError("texts debe ser una lista.")
        if not all(isinstance(text, str) for text in texts):
            raise TypeError("Todos los textos deben ser cadenas.")
        words = set()
        for text in texts:
            words.update(tokenize_for_model(text))
        self.vocabulary = {
            word: index
            for index, word in enumerate(sorted(words))
        }
    def transform(self, text: str) -> list[int]:
        """Convierte un texto en un vector de frecuencias."""
        if not isinstance(text, str):
            raise TypeError("El texto debe ser una cadena.")
        if not self.vocabulary:
            raise RuntimeError("Primero debes construir el vocabulario.")
        vector = [0] * len(self.vocabulary)
        for word in tokenize_for_model(text):
            index = self.vocabulary.get(word)
            if index is not None:
                vector[index] += 1
        return vector
    def fit_transform(self, texts: list[str]) -> list[list[int]]:
        """Construye el vocabulario y transforma los textos."""
        self.fit(texts)
        return [self.transform(text) for text in texts]