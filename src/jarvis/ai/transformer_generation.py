import math
import random
def _validate_positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value <= 0:
        raise ValueError(f"{name} debe ser mayor que cero.")
def _validate_non_negative_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value < 0:
        raise ValueError(f"{name} no puede ser negativo.")
def _validate_token_ids(token_ids, vocab_size):
    if not isinstance(token_ids, (list, tuple)):
        raise TypeError("Los IDs deben ser una lista o tupla.")
    if not token_ids:
        raise ValueError("La secuencia inicial no puede estar vacía.")
    for token_id in token_ids:
        if isinstance(token_id, bool) or not isinstance(token_id, int):
            raise TypeError("Los IDs de tokens deben ser enteros.")
        if token_id < 0 or token_id >= vocab_size:
            raise ValueError(f"ID de token fuera del vocabulario: {token_id}")
def _softmax(values):
    if not values:
        raise ValueError("No hay logits para calcular probabilidades.")
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) for value in values):
        raise ValueError("Los logits deben ser números finitos.")
    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]
class TransformerGenerator:
    """Genera texto autoregresivo usando un Transformer causal entrenado."""
    def __init__(self, model, vocabulary, seed=None):
        if not callable(getattr(model, "next_token_logits", None)):
            raise TypeError("model debe proporcionar next_token_logits().")
        if not hasattr(model, "vocab_size") or not hasattr(model, "max_length"):
            raise TypeError("model debe tener vocab_size y max_length.")
        if not callable(getattr(vocabulary, "encode", None)):
            raise TypeError("vocabulary debe proporcionar encode().")
        if not callable(getattr(vocabulary, "decode", None)):
            raise TypeError("vocabulary debe proporcionar decode().")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise TypeError("seed debe ser un entero o None.")
        _validate_positive_integer(model.vocab_size, "model.vocab_size")
        _validate_positive_integer(model.max_length, "model.max_length")
        self.model = model
        self.vocabulary = vocabulary
        self.seed = seed
        self._random = random.Random(seed)
        self.eos_id = self._get_special_token_id("<|end|>")
    def _get_special_token_id(self, token):
        converter = getattr(self.vocabulary, "token_to_id", None)
        if callable(converter):
            try:
                token_id = converter(token)
            except (KeyError, ValueError):
                return None
        elif isinstance(converter, dict):
            token_id = converter.get(token)
        else:
            return None
        if token_id is None:
            return None
        if isinstance(token_id, bool) or not isinstance(token_id, int):
            raise TypeError("El ID del token especial debe ser un entero.")
        if token_id < 0 or token_id >= self.model.vocab_size:
            raise ValueError("El token especial tiene un ID fuera del vocabulario.")
        return token_id
    def _encode_prompt(self, prompt, add_bos=False):
        if isinstance(prompt, str):
            try:
                token_ids = self.vocabulary.encode(prompt, add_bos=add_bos)
            except TypeError as error:
                raise TypeError("Vocabulary.encode debe aceptar add_bos.") from error
        elif isinstance(prompt, (list, tuple)):
            if add_bos:
                raise ValueError("add_bos solo se puede usar con prompts de texto.")
            token_ids = list(prompt)
        else:
            raise TypeError("prompt debe ser texto o una lista de IDs.")
        _validate_token_ids(token_ids, self.model.vocab_size)
        return list(token_ids)
    def _sample_token(self, logits, temperature, top_k, top_p):
        if not isinstance(logits, (list, tuple)) or len(logits) != self.model.vocab_size:
            raise ValueError("El modelo debe devolver un logit por cada token.")
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in logits
        ):
            raise ValueError("Los logits deben ser números finitos.")
        if temperature == 0:
            return max(range(len(logits)), key=logits.__getitem__)
        scaled = [value / temperature for value in logits]
        probabilities = _softmax(scaled)
        candidates = sorted(
            range(len(probabilities)),
            key=probabilities.__getitem__,
            reverse=True,
        )
        if top_k is not None:
            candidates = candidates[:top_k]
        if top_p < 1.0:
            selected = []
            cumulative = 0.0
            for token_id in candidates:
                selected.append(token_id)
                cumulative += probabilities[token_id]
                if cumulative >= top_p:
                    break
            candidates = selected
        total = sum(probabilities[token_id] for token_id in candidates)
        if total <= 0 or not math.isfinite(total):
            raise ValueError("No se pudieron normalizar las probabilidades.")
        threshold = self._random.random() * total
        cumulative = 0.0
        for token_id in candidates:
            cumulative += probabilities[token_id]
            if threshold < cumulative:
                return token_id
        return candidates[-1]
    def generate_ids(self, prompt, max_new_tokens=50, temperature=1.0, top_k=None, top_p=1.0, add_bos=False, stop_at_eos=True):
        """Devuelve los IDs generados, incluyendo los IDs del prompt."""
        _validate_non_negative_integer(max_new_tokens, "max_new_tokens")
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(temperature) or temperature < 0:
            raise ValueError("temperature debe ser un número finito mayor o igual que cero.")
        if top_k is not None:
            _validate_positive_integer(top_k, "top_k")
        if isinstance(top_p, bool) or not isinstance(top_p, (int, float)) or not math.isfinite(top_p) or not 0 < top_p <= 1:
            raise ValueError("top_p debe estar entre 0 y 1.")
        if not isinstance(add_bos, bool):
            raise TypeError("add_bos debe ser booleano.")
        if not isinstance(stop_at_eos, bool):
            raise TypeError("stop_at_eos debe ser booleano.")
        token_ids = self._encode_prompt(prompt, add_bos=add_bos)
        for _ in range(max_new_tokens):
            context = token_ids[-self.model.max_length:]
            logits = self.model.next_token_logits(context)
            next_id = self._sample_token(logits, float(temperature), top_k, float(top_p))
            token_ids.append(next_id)
            if stop_at_eos and self.eos_id is not None and next_id == self.eos_id:
                break
        return token_ids
    def generate(self, prompt, max_new_tokens=50, temperature=1.0, top_k=None, top_p=1.0, add_bos=False, stop_at_eos=True):
        """Genera y decodifica texto a partir de un prompt."""
        token_ids = self.generate_ids(prompt, max_new_tokens=max_new_tokens, temperature=temperature, top_k=top_k, top_p=top_p, add_bos=add_bos, stop_at_eos=stop_at_eos)
        return self.vocabulary.decode(token_ids, skip_special_tokens=True)