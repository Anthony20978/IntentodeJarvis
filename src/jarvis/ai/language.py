import re
import unicodedata
LANGUAGE_MODEL_SPECIAL_TOKENS = (
    "<|pad|>",
    "<|unk|>",
    "<|bos|>",
    "<|user|>",
    "<|assistant|>",
    "<|system|>",
    "<|end|>",
)
def normalize_text(text: str) -> str:
    """Normaliza un texto para facilitar su procesamiento."""
    if not isinstance(text, str):
        raise TypeError("El texto debe ser una cadena.")
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text
def tokenize(text: str) -> list[str]:
    """Divide el texto en palabras y signos de puntuación."""
    normalized = unicodedata.normalize("NFC", normalize_text(text))
    return re.findall(r"[^\W_]+|[^\w\s]", normalized)
def prepare_text(text: str) -> str:
    """Prepara el texto para su posterior análisis."""
    return normalize_text(text)
def normalize_for_matching(text: str) -> str:
    """Normaliza texto para comparar expresiones ignorando tildes."""
    normalized = normalize_text(text)
    replacements = str.maketrans({
        "á": "a",
        "é": "e",
        "í": "i",
        "ó": "o",
        "ú": "u",
        "ü": "u"
    })
    return normalized.translate(replacements)
def tokenize_for_model(text: str) -> list[str]:
    """
    Convierte un texto en tokens normalizados para el modelo.
    Ignora signos de puntuación y conserva palabras y números.
    """
    normalized = normalize_for_matching(text)
    return re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)
def tokenize_for_language_model(text: str) -> list[str]:
    """
    Convierte texto conversacional en tokens para un modelo de lenguaje.
    Conserva palabras, números, puntuación y tokens especiales.
    """
    if not isinstance(text, str):
        raise TypeError("El texto debe ser una cadena.")
    normalized = unicodedata.normalize("NFC", text.strip().lower())
    pattern = r"<\|[a-z_]+\|>|[^\W_]+|[^\w\s]"
    return re.findall(pattern, normalized, flags=re.UNICODE)