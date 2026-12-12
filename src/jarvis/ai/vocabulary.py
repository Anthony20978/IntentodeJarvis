from datetime import datetime, timezone
from collections import Counter
from jarvis.datatypes import DataTypeManager
from jarvis.ai.language import tokenize_for_language_model, LANGUAGE_MODEL_SPECIAL_TOKENS
class Vocabulary:
    """Construye y administra el vocabulario de un modelo de lenguaje."""
    def __init__(self):
        self.special_tokens = list(LANGUAGE_MODEL_SPECIAL_TOKENS)
        if "<|unk|>" not in self.special_tokens:
            raise ValueError("El vocabulario necesita el token <|unk|>.")
        if len(set(self.special_tokens)) != len(self.special_tokens):
            raise ValueError("Hay tokens especiales duplicados.")
        self.token_to_id = {token: index for index, token in enumerate(self.special_tokens)}
        self.id_to_token = list(self.special_tokens)
        self.manager =  DataTypeManager(integration="core")
        try:
            self.manager._create_global_type(
                name="vocabulary",
                identifier="name",
                fields={
                    "name":"text",
                    "tokens":"json",
                    "special_tokens":"json",
                    "tokenizer_version":"text",
                    "format_version":"integer",
                    "token_count":"integer",
                    "created_at":"datetime",
                    "updated_at":"datetime",
                }
            )
        except:
            pass
    def __len__(self):
        return len(self.id_to_token)
    @property
    def unk_id(self):
        return self.token_to_id["<|unk|>"]
    def fit(self, texts, min_frequency=1):
        """Construye el vocabulario a partir de una colección de textos."""
        if isinstance(texts, str):
            raise TypeError("texts debe ser una colección de textos, no una cadena.")
        if not isinstance(min_frequency, int) or isinstance(min_frequency, bool) or min_frequency < 1:
            raise ValueError("min_frequency debe ser un entero positivo.")
        counter = Counter()
        first_seen = []
        seen = set()
        for text in texts:
            if not isinstance(text, str):
                raise TypeError("Todos los elementos de texts deben ser cadenas.")
            for token in tokenize_for_language_model(text):
                counter[token] += 1
                if token not in seen:
                    seen.add(token)
                    first_seen.append(token)
        self.token_to_id = {token: index for index, token in enumerate(self.special_tokens)}
        self.id_to_token = list(self.special_tokens)
        for token in first_seen:
            if token not in self.token_to_id and counter[token] >= min_frequency:
                self.token_to_id[token] = len(self.id_to_token)
                self.id_to_token.append(token)
        return self
    def encode(self, text, add_bos=False, add_eos=False):
        """Convierte un texto en una secuencia de IDs."""
        if not isinstance(text, str):
            raise TypeError("El texto debe ser una cadena.")
        tokens = tokenize_for_language_model(text)
        ids = [self.token_to_id.get(token, self.unk_id) for token in tokens]
        if add_bos:
            ids.insert(0, self.token_to_id["<|bos|>"])
        if add_eos:
            ids.append(self.token_to_id["<|end|>"])
        return ids
    def decode(self, ids, skip_special_tokens=True):
        """Convierte una secuencia de IDs en texto."""
        if not isinstance(ids, (list, tuple)):
            raise TypeError("ids debe ser una lista o tupla.")
        tokens = []
        for token_id in ids:
            if not isinstance(token_id, int) or isinstance(token_id, bool):
                raise TypeError("Todos los IDs deben ser enteros.")
            if token_id < 0 or token_id >= len(self.id_to_token):
                raise ValueError(f"ID fuera del vocabulario: {token_id}")
            token = self.id_to_token[token_id]
            if skip_special_tokens and token in self.special_tokens:
                continue
            tokens.append(token)
        text = " ".join(tokens)
        return text.replace(" ,", ",").replace(" .", ".").replace(" !", "!").replace(" ?", "?").replace(" :", ":").replace(" ;", ";").replace(" ¿ ", "¿").replace(" ¡ ", "¡")
    def save(self,name:str):
        if not isinstance(name,str):
            raise ValueError("El nombre debe ser texto")
        data = {
            "format_version":1,
            "tokenizer_version":"0.0.1",
            "created_at":str(datetime.now(timezone.utc)),
            "updated_at":str(datetime.now(timezone.utc)),
            "name": name
        }
        data["special_tokens"] = self.special_tokens
        data["tokens"] = self.id_to_token
        data["token_count"] = len(self.id_to_token)
        self.manager.create_object(
            type_name="vocabulary",
            data=data,
            )
    @classmethod
    def load(cls,name):
        vocabulary = cls()
        data = vocabulary.manager.get_object(
            type_name="vocabulary",
            identifier=name
        )
        if data is None:
            raise ValueError("El vocabulario indicado no existe.")
        special_tokens = data.get("special_tokens")
        tokens = data.get("tokens")
        if not isinstance(special_tokens, list) or not isinstance(tokens, list):
            raise ValueError("El archivo no contiene listas de tokens válidas.")
        if not all(isinstance(token, str) for token in special_tokens + tokens):
            raise ValueError("Todos los tokens deben ser cadenas.")
        if not special_tokens or "<|unk|>" not in special_tokens:
            raise ValueError("Falta el token especial <|unk|>.")
        if len(set(special_tokens)) != len(special_tokens):
            raise ValueError("Hay tokens especiales duplicados.")
        if tokens[:len(special_tokens)] != special_tokens:
            raise ValueError("Los tokens especiales no coinciden con el inicio del vocabulario.")
        if len(set(tokens)) != len(tokens):
            raise ValueError("El vocabulario contiene tokens duplicados.")
        vocabulary.special_tokens = special_tokens
        vocabulary.id_to_token = tokens
        vocabulary.token_to_id = {token: index for index, token in enumerate(tokens)}
        return vocabulary