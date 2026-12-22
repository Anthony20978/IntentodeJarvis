from jarvis.datatypes import DataTypeManager
from datetime import datetime, timezone
class TransformerDataset:
    """Prepara textos en bloques de tokens para entrenar un Transformer causal."""
    def __init__(self, vocabulary, max_length, stride=None, add_bos=True, add_eos=True):
        if not callable(getattr(vocabulary, "encode", None)):
            raise TypeError("vocabulary debe implementar encode().")
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length debe ser un entero.")
        if max_length <= 0:
            raise ValueError("max_length debe ser mayor que cero.")
        if stride is None:
            stride = max_length
        if isinstance(stride, bool) or not isinstance(stride, int):
            raise TypeError("stride debe ser un entero.")
        if stride <= 0 or stride > max_length:
            raise ValueError("stride debe estar entre 1 y max_length.")
        if not isinstance(add_bos, bool) or not isinstance(add_eos, bool):
            raise TypeError("add_bos y add_eos deben ser booleanos.")
        self.vocabulary = vocabulary
        self.max_length = max_length
        self.stride = stride
        self.add_bos = add_bos
        self.add_eos = add_eos
        self.sequences = []
        try:
            with DataTypeManager() as dt:
                dt._create_global_type(
                    name="transformer_datasets",
                    identifier="name",
                    fields={
                        "name":"text",
                        "sequences":"json",
                        "vocabulary_name":"text",
                        "vocab_size":"integer",
                        "max_length":"integer",
                        "stride":"integer",
                        "add_bos":"boolean",
                        "add_eos":"boolean",
                        "sequence_count":"integer",
                        "token_count":"integer",
                        "format_version":"integer",
                        "created_at":"datetime",
                        "updated_at":"datetime",
                    }
                )
        except Exception:
            pass
    def __len__(self):
        return len(self.sequences)
    def __iter__(self):
        return iter(self.sequences)
    def __getitem__(self, index):
        return self.sequences[index]
    def _validate_texts(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        if not isinstance(texts, (list, tuple)):
            raise TypeError("texts debe ser una cadena o una colección de cadenas.")
        for text in texts:
            if not isinstance(text, str):
                raise TypeError("Todos los elementos de texts deben ser cadenas.")
        return texts
    def _validate_encoded(self, ids):
        if not isinstance(ids, (list, tuple)):
            raise TypeError("vocabulary.encode() debe devolver una lista o tupla.")
        for token_id in ids:
            if isinstance(token_id, bool) or not isinstance(token_id, int):
                raise TypeError("Los IDs generados deben ser enteros.")
            if token_id < 0:
                raise ValueError("Los IDs de tokens no pueden ser negativos.")
        return list(ids)
    def _split_sequence(self, token_ids):
        blocks = []
        for start in range(0, len(token_ids) - 1, self.stride):
            block = token_ids[start:start + self.max_length + 1]
            if len(block) < 2:
                break
            blocks.append(block)
        return blocks
    def build(self, texts):
        """Codifica los textos y construye los bloques de entrenamiento."""
        texts = self._validate_texts(texts)
        sequences = []
        for text in texts:
            token_ids = self.vocabulary.encode(
                text,
                add_bos=self.add_bos,
                add_eos=self.add_eos,
            )
            token_ids = self._validate_encoded(token_ids)
            sequences.extend(self._split_sequence(token_ids))
        self.sequences = sequences
        return self
    def to_list(self):
        """Devuelve una copia de las secuencias preparadas."""
        return [list(sequence) for sequence in self.sequences]
    def save(self, name, vocabulary_name):
        """Guarda el dataset asociado a un vocabulario y a la cuenta activa."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name debe ser una cadena no vacía.")
        if not isinstance(vocabulary_name, str) or not vocabulary_name.strip():
            raise ValueError("vocabulary_name debe ser una cadena no vacía.")
        sequences = self.to_list()
        now = datetime.now(timezone.utc).isoformat()
        data = {
            "name": name.strip(),
            "sequences": sequences,
            "vocabulary_name": vocabulary_name.strip(),
            "vocab_size": len(self.vocabulary),
            "max_length": self.max_length,
            "stride": self.stride,
            "add_bos": self.add_bos,
            "add_eos": self.add_eos,
            "sequence_count": len(sequences),
            "token_count": sum(len(sequence) for sequence in sequences),
            "format_version": 1,
            "created_at": now,
            "updated_at": now,
        }
        with DataTypeManager() as manager:
            manager.create_object(type_name="transformer_datasets", data=data)
        self.vocabulary_name = vocabulary_name.strip()
        return self
    @classmethod
    def load(cls, name, vocabulary):
        """Recupera un dataset de la cuenta activa."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name debe ser una cadena no vacía.")
        if not callable(getattr(vocabulary, "encode", None)):
            raise TypeError("vocabulary debe implementar encode().")
        with DataTypeManager() as manager:
            data = manager.get_object(
                type_name="transformer_datasets",
                identifier=name.strip(),
            )
        if data is None:
            raise ValueError("El dataset indicado no existe.")
        if not hasattr(data, "get"):
            raise TypeError("Los datos recuperados deben ser un mapping.")
        if data.get("format_version") != 1:
            raise ValueError("Versión de dataset no compatible.")
        if data.get("vocab_size") != len(vocabulary):
            raise ValueError("El vocabulario no coincide con el utilizado por el dataset.")
        sequences = data.get("sequences")
        if not isinstance(sequences, list):
            raise ValueError("sequences debe ser una lista.")
        max_length = data.get("max_length")
        stride = data.get("stride")
        add_bos = data.get("add_bos")
        add_eos = data.get("add_eos")
        dataset = cls(
            vocabulary=vocabulary,
            max_length=max_length,
            stride=stride,
            add_bos=add_bos,
            add_eos=add_eos,
        )
        normalized = []
        for sequence in sequences:
            if not isinstance(sequence, list) or len(sequence) < 2:
                raise ValueError("El dataset contiene una secuencia inválida.")
            if len(sequence) > max_length + 1:
                raise ValueError("Una secuencia supera max_length.")
            for token_id in sequence:
                if isinstance(token_id, bool) or not isinstance(token_id, int):
                    raise ValueError("El dataset contiene IDs de tokens inválidos.")
                if token_id < 0 or token_id >= len(vocabulary):
                    raise ValueError("El dataset contiene un ID fuera del vocabulario.")
            normalized.append(list(sequence))
        dataset.sequences = normalized
        dataset.vocabulary_name = data.get("vocabulary_name")
        return dataset