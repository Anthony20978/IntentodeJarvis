import math
import random
from jarvis.ai.layers import Dense
from jarvis.ai.activations import softmax
from jarvis.ai.tensor import Tensor, _get_backend
def _is_torch_backend(backend):
    return hasattr(backend, "Tensor") and hasattr(backend, "device")
def _reduce(backend, operation, values, axis, keepdims=False):
    if _is_torch_backend(backend):
        return getattr(backend, operation)(values, dim=axis, keepdim=keepdims)
    return getattr(backend, operation)(values, axis=axis, keepdims=keepdims)
def _max(backend, values, axis, keepdims=False):
    result = _reduce(backend, "max", values, axis, keepdims)
    return result.values if _is_torch_backend(backend) else result
def _transpose_axes(values, *axes):
    if _is_torch_backend(_get_backend()):
        return values.permute(*axes)
    return values.transpose(*axes)
def _validate_positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value <= 0:
        raise ValueError(f"{name} debe ser mayor que cero.")
def _validate_token_ids(token_ids, vocab_size):
    if not isinstance(token_ids, (list, tuple)):
        raise TypeError("token_ids debe ser una lista o tupla.")
    if not token_ids:
        raise ValueError("La secuencia de tokens no puede estar vacía.")
    for token_id in token_ids:
        if isinstance(token_id, bool) or not isinstance(token_id, int):
            raise TypeError("Los IDs de tokens deben ser enteros.")
        if token_id < 0 or token_id >= vocab_size:
            raise ValueError(f"ID de token fuera del vocabulario: {token_id}")
def _validate_sequence(inputs, embedding_dim):
    if not isinstance(inputs, Tensor):
        raise TypeError("inputs debe ser un Tensor.")
    if inputs.ndim != 2:
        raise ValueError("La entrada debe ser una matriz 2D.")
    if inputs.shape[0] <= 0:
        raise ValueError("La secuencia no puede estar vacía.")
    if inputs.shape[1] != embedding_dim:
        raise ValueError("La dimensión de los embeddings no coincide.")
def _slice_columns(tensor, start, stop):
    backend = _get_backend()
    rows, columns = tensor.shape
    if backend is not None:
        values = tensor.data.reshape(rows, columns)[:, start:stop]
        return Tensor(values, shape=(rows, stop - start))
    values = [tensor.data[row * columns + column] for row in range(rows) for column in range(start, stop)]
    return Tensor(values, shape=(rows, stop - start))
class TokenEmbedding:
    """Convierte IDs de tokens en vectores entrenables."""
    def __init__(self, vocab_size, embedding_dim, seed=None):
        _validate_positive_integer(vocab_size, "vocab_size")
        _validate_positive_integer(embedding_dim, "embedding_dim")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        generator = random.Random(seed)
        scale = 1.0 / math.sqrt(embedding_dim)
        self.vocab_size = vocab_size
        self.embedding_dim = embedding_dim
        self.weights = Tensor(
            [
                generator.uniform(-scale, scale)
                for _ in range(vocab_size * embedding_dim)
            ],
            shape=(vocab_size, embedding_dim),
        )
        self.grad_weights = Tensor.zeros((vocab_size, embedding_dim))
        self._last_token_ids = None
    def forward(self, token_ids):
        _validate_token_ids(token_ids, self.vocab_size)
        self._last_token_ids = list(token_ids)
        backend = _get_backend()
        if backend is not None:
            if _is_torch_backend(backend):
                indices = backend.tensor(
                    token_ids,
                    dtype=backend.long,
                    device=self.weights.data.device,
                )
            else:
                indices = backend.asarray(token_ids, dtype=backend.int64)
            values = self.weights.data.reshape(
                self.vocab_size, self.embedding_dim
            )[indices]
            return Tensor(values, shape=(len(token_ids), self.embedding_dim))
        values = []
        for token_id in token_ids:
            start = token_id * self.embedding_dim
            values.extend(self.weights.data[start:start + self.embedding_dim])
        return Tensor(values, shape=(len(token_ids), self.embedding_dim))
    def backward(self, output_gradients, accumulate=False):
        if self._last_token_ids is None:
            raise RuntimeError("Debe ejecutarse forward antes de backward.")
        if not isinstance(output_gradients, Tensor):
            raise TypeError("output_gradients debe ser un Tensor.")
        if not isinstance(accumulate, bool):
            raise TypeError("accumulate debe ser booleano.")
        expected_shape = (len(self._last_token_ids), self.embedding_dim)
        if output_gradients.shape != expected_shape:
            raise ValueError("La forma de los gradientes no coincide.")
        backend = _get_backend()
        if backend is not None:
            if _is_torch_backend(backend):
                gradients = (
                    self.grad_weights.data.reshape(
                        self.vocab_size, self.embedding_dim
                    ).clone()
                    if accumulate
                    else backend.zeros(
                        (self.vocab_size, self.embedding_dim),
                        dtype=self.grad_weights.data.dtype,
                        device=self.grad_weights.data.device,
                    )
                )
                indices = backend.tensor(
                    self._last_token_ids,
                    dtype=backend.long,
                    device=gradients.device,
                )
                gradients.index_add_(
                    0, indices, output_gradients.data.reshape(expected_shape)
                )
            else:
                gradients = (
                    self.grad_weights.data.reshape(
                        self.vocab_size, self.embedding_dim
                    ).copy()
                    if accumulate
                    else backend.zeros(
                        (self.vocab_size, self.embedding_dim),
                        dtype=self.grad_weights.data.dtype,
                    )
                )
                indices = backend.asarray(
                    self._last_token_ids, dtype=backend.int64
                )
                backend.add.at(
                    gradients, indices, output_gradients.data.reshape(expected_shape)
                )
            self.grad_weights = Tensor(
                gradients, shape=(self.vocab_size, self.embedding_dim)
            )
            return None
        gradients = list(self.grad_weights.data) if accumulate else [0.0] * (self.vocab_size * self.embedding_dim)
        for row, token_id in enumerate(self._last_token_ids):
            for column in range(self.embedding_dim):
                source = row * self.embedding_dim + column
                target = token_id * self.embedding_dim + column
                gradients[target] += output_gradients.data[source]
        self.grad_weights = Tensor(gradients, shape=(self.vocab_size, self.embedding_dim))
        return None
class PositionalEncoding:
    """Agrega información de posición mediante funciones sinusoidales."""
    def __init__(self, embedding_dim, max_length=512):
        _validate_positive_integer(embedding_dim, "embedding_dim")
        _validate_positive_integer(max_length, "max_length")
        self.embedding_dim = embedding_dim
        self.max_length = max_length
        values = []
        for position in range(max_length):
            for index in range(embedding_dim):
                exponent = (2 * (index // 2)) / embedding_dim
                angle = position / (10000 ** exponent)
                value = math.sin(angle) if index % 2 == 0 else math.cos(angle)
                values.append(value)
        self.encoding = Tensor(
            values,
            shape=(max_length, embedding_dim),
        )
    def forward(self, inputs):
        _validate_sequence(inputs, self.embedding_dim)
        sequence_length = inputs.shape[0]
        if sequence_length > self.max_length:
            raise ValueError("La secuencia supera max_length.")
        backend = _get_backend()
        if backend is not None:
            positions = self.encoding.data.reshape(self.max_length, self.embedding_dim)[:sequence_length]
            return Tensor(inputs.data.reshape(inputs.shape) + positions, shape=inputs.shape)
        positions = Tensor(self.encoding.data[:sequence_length * self.embedding_dim], shape=inputs.shape)
        return inputs + positions
    def backward(self, output_gradients):
        """Propaga el gradiente sin modificarlo porque la codificación es fija."""
        _validate_sequence(output_gradients, self.embedding_dim)
        if output_gradients.shape[0] > self.max_length:
            raise ValueError("La secuencia supera max_length.")
        return output_gradients
class LayerNorm:
    def __init__(self, embedding_dim, epsilon=1e-5):
        _validate_positive_integer(embedding_dim, "embedding_dim")
        if isinstance(epsilon, bool) or not isinstance(epsilon, (int, float)) or not math.isfinite(epsilon) or epsilon <= 0:
            raise ValueError("epsilon debe ser positivo y finito.")
        self.embedding_dim = embedding_dim
        self.epsilon = float(epsilon)
        self.gamma = Tensor.ones((embedding_dim,))
        self.beta = Tensor.zeros((embedding_dim,))
        self.grad_gamma = Tensor.zeros((embedding_dim,))
        self.grad_beta = Tensor.zeros((embedding_dim,))
        self._normalized = None
        self._inverse_std = None
    def forward(self, inputs):
        _validate_sequence(inputs, self.embedding_dim)
        backend = _get_backend()
        rows, columns = inputs.shape
        if backend is not None:
            values = inputs.data.reshape(rows, columns)
            mean = _reduce(backend, "mean", values, 1, True)
            centered = values - mean
            variance = _reduce(backend, "mean", centered * centered, 1, True)
            inverse_std = 1.0 / backend.sqrt(variance + self.epsilon)
            normalized = centered * inverse_std
            self._normalized = normalized
            self._inverse_std = inverse_std
            result = normalized * self.gamma.data.reshape(1, columns) + self.beta.data.reshape(1, columns)
            return Tensor(result, shape=inputs.shape)
        values = []
        normalized = []
        inverse_std = []
        for row in range(rows):
            start = row * columns
            current = inputs.data[start:start + columns]
            mean = sum(current) / columns
            variance = sum((value - mean) ** 2 for value in current) / columns
            scale = 1.0 / math.sqrt(variance + self.epsilon)
            row_normalized = [(value - mean) * scale for value in current]
            normalized.extend(row_normalized)
            inverse_std.append(scale)
            values.extend(row_normalized[index] * self.gamma.data[index] + self.beta.data[index] for index in range(columns))
        self._normalized = normalized
        self._inverse_std = inverse_std
        return Tensor(values, shape=inputs.shape)
    def backward(self, output_gradients, accumulate=False):
        if self._normalized is None or self._inverse_std is None:
            raise RuntimeError("Debe ejecutarse forward antes de backward.")
        if not isinstance(output_gradients, Tensor):
            raise TypeError("output_gradients debe ser un Tensor.")
        if not isinstance(accumulate, bool):
            raise TypeError("accumulate debe ser booleano.")
        rows, columns = output_gradients.shape
        if columns != self.embedding_dim or rows != (self._normalized.shape[0] if hasattr(self._normalized, "shape") else len(self._inverse_std)):
            raise ValueError("La forma de los gradientes no coincide.")
        backend = _get_backend()
        if backend is not None:
            normalized = self._normalized.reshape(rows, columns)
            gradients = output_gradients.data.reshape(rows, columns)
            scaled = gradients * self.gamma.data.reshape(1, columns)
            mean_gradient = _reduce(backend, "mean", scaled, 1, True)
            mean_product = _reduce(backend, "mean", scaled * normalized, 1, True)
            inverse_std = self._inverse_std.reshape(rows, 1)
            input_gradients = inverse_std * (scaled - mean_gradient - normalized * mean_product)
            grad_gamma = _reduce(backend, "sum", gradients * normalized, 0)
            grad_beta = _reduce(backend, "sum", gradients, 0)
            if accumulate:
                grad_gamma = self.grad_gamma.data + grad_gamma
                grad_beta = self.grad_beta.data + grad_beta
            self.grad_gamma = Tensor(grad_gamma, shape=(columns,))
            self.grad_beta = Tensor(grad_beta, shape=(columns,))
            return Tensor(input_gradients, shape=output_gradients.shape)
        grad_gamma = [0.0] * columns
        grad_beta = [0.0] * columns
        input_gradients = []
        for row in range(rows):
            start = row * columns
            normalized = self._normalized[start:start + columns]
            gradients = output_gradients.data[start:start + columns]
            scaled = [gradients[index] * self.gamma.data[index] for index in range(columns)]
            mean_gradient = sum(scaled) / columns
            mean_product = sum(scaled[index] * normalized[index] for index in range(columns)) / columns
            scale = self._inverse_std[row]
            input_gradients.extend(scale * (scaled[index] - mean_gradient - normalized[index] * mean_product) for index in range(columns))
            for index in range(columns):
                grad_gamma[index] += gradients[index] * normalized[index]
                grad_beta[index] += gradients[index]
        grad_gamma = Tensor(grad_gamma)
        grad_beta = Tensor(grad_beta)
        if accumulate:
            grad_gamma = self.grad_gamma + grad_gamma
            grad_beta = self.grad_beta + grad_beta
        self.grad_gamma = grad_gamma
        self.grad_beta = grad_beta
        return Tensor(input_gradients, shape=(rows, columns))
class MultiHeadSelfAttention:
    """Calcula atención propia con máscara causal."""
    def __init__(
        self,
        embedding_dim,
        num_heads,
        causal=True,
        seed=None,
    ):
        _validate_positive_integer(embedding_dim, "embedding_dim")
        _validate_positive_integer(num_heads, "num_heads")
        if embedding_dim % num_heads != 0:
            raise ValueError(
                "embedding_dim debe ser divisible entre num_heads."
            )
        if not isinstance(causal, bool):
            raise TypeError("causal debe ser booleano.")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        generator = random.Random(seed)
        self.embedding_dim = embedding_dim
        self.num_heads = num_heads
        self.head_dim = embedding_dim // num_heads
        self.causal = causal
        self.query = Dense(
            embedding_dim, embedding_dim, activation="none",
            seed=generator.randrange(2**31),
        )
        self.key = Dense(
            embedding_dim, embedding_dim, activation="none",
            seed=generator.randrange(2**31),
        )
        self.value = Dense(
            embedding_dim, embedding_dim, activation="none",
            seed=generator.randrange(2**31),
        )
        self.output = Dense(
            embedding_dim, embedding_dim, activation="none",
            seed=generator.randrange(2**31),
        )
        self._head_cache = None
        self._sequence_length = None    
    def forward(self, inputs):
        _validate_sequence(inputs, self.embedding_dim)
        backend = _get_backend()
        if backend is None:
            queries = self.query.forward(inputs)
            keys = self.key.forward(inputs)
            values = self.value.forward(inputs)
            sequence_length = inputs.shape[0]
            combined = [[] for _ in range(sequence_length)]
            head_cache = []
            for head in range(self.num_heads):
                start = head * self.head_dim
                stop = start + self.head_dim
                q = _slice_columns(queries, start, stop)
                k = _slice_columns(keys, start, stop)
                v = _slice_columns(values, start, stop)
                head_weights = []
                for position in range(sequence_length):
                    scores = []
                    for previous in range(sequence_length):
                        if self.causal and previous > position:
                            scores.append(float("-inf"))
                            continue
                        dot = sum(q.data[position * self.head_dim + index] * k.data[previous * self.head_dim + index] for index in range(self.head_dim))
                        scores.append(dot / math.sqrt(self.head_dim))
                    maximum = max(scores)
                    exponentials = [math.exp(score - maximum) for score in scores]
                    total = sum(exponentials)
                    weights = [value / total for value in exponentials]
                    head_weights.append(weights)
                    for index in range(self.head_dim):
                        combined[position].append(sum(weights[previous] * v.data[previous * self.head_dim + index] for previous in range(sequence_length)))
                head_cache.append((q, k, v, head_weights))
            attended = Tensor([value for row in combined for value in row], shape=(sequence_length, self.embedding_dim))
            self._head_cache = head_cache
            self._sequence_length = sequence_length
            return self.output.forward(attended)
        sequence_length = inputs.shape[0]
        queries = _transpose_axes(
            self.query.forward(inputs).data.reshape(
                sequence_length, self.num_heads, self.head_dim
            ), 1, 0, 2
        )
        keys = _transpose_axes(
            self.key.forward(inputs).data.reshape(
                sequence_length, self.num_heads, self.head_dim
            ), 1, 0, 2
        )
        values = _transpose_axes(
            self.value.forward(inputs).data.reshape(
                sequence_length, self.num_heads, self.head_dim
            ), 1, 0, 2
        )
        scores = backend.matmul(
            queries, _transpose_axes(keys, 0, 2, 1)
        ) / math.sqrt(self.head_dim)
        if self.causal:
            if _is_torch_backend(backend):
                mask_values = backend.ones(
                    (sequence_length, sequence_length),
                    dtype=backend.bool,
                    device=scores.device,
                )
                mask = backend.triu(mask_values, diagonal=1)
            else:
                mask_values = backend.ones(
                    (sequence_length, sequence_length),
                    dtype=backend.bool,
                )
                mask = backend.triu(mask_values, k=1)
            scores = backend.where(mask[None, :, :], -backend.inf, scores)
        scores = scores - _max(backend, scores, -1, True)
        weights = backend.exp(scores)
        weights = weights / _reduce(backend, "sum", weights, -1, True)
        attended = _transpose_axes(
            backend.matmul(weights, values), 1, 0, 2
        ).reshape(sequence_length, self.embedding_dim)
        self._head_cache = (queries, keys, values, weights)
        self._sequence_length = sequence_length
        return self.output.forward(Tensor(attended, shape=(sequence_length, self.embedding_dim)))
    def backward(self, output_gradients, accumulate=False):
        if self._head_cache is None or self._sequence_length is None:
            raise RuntimeError("Debe ejecutarse forward antes de backward.")
        expected_shape = (self._sequence_length, self.embedding_dim)
        if not isinstance(output_gradients, Tensor):
            raise TypeError("output_gradients debe ser un Tensor.")
        if output_gradients.shape != expected_shape:
            raise ValueError("La forma de los gradientes no coincide.")
        grad_attended = self.output.backward(output_gradients, accumulate=accumulate)
        backend = _get_backend()
        if backend is not None:
            queries, keys, values, weights = self._head_cache
            length = self._sequence_length
            grad_output = _transpose_axes(
                grad_attended.data.reshape(
                    length, self.num_heads, self.head_dim
                ), 1, 0, 2
            )
            grad_values = backend.matmul(
                _transpose_axes(weights, 0, 2, 1), grad_output
            )
            grad_weights = backend.matmul(
                grad_output, _transpose_axes(values, 0, 2, 1)
            )
            grad_scores = weights * (
                grad_weights - _reduce(
                    backend, "sum", grad_weights * weights, -1, True
                )
            )
            scale = 1.0 / math.sqrt(self.head_dim)
            grad_queries = backend.matmul(grad_scores, keys) * scale
            grad_keys = backend.matmul(
                _transpose_axes(grad_scores, 0, 2, 1), queries
            ) * scale
            def merge_heads(values):
                return Tensor(
                    _transpose_axes(values, 1, 0, 2).reshape(
                        length,
                        self.embedding_dim,
                    ),
                    shape=expected_shape,
                )
            grad_q_input = self.query.backward(merge_heads(grad_queries), accumulate=accumulate)
            grad_k_input = self.key.backward(merge_heads(grad_keys), accumulate=accumulate)
            grad_v_input = self.value.backward(merge_heads(grad_values), accumulate=accumulate)
            return grad_q_input + grad_k_input + grad_v_input
        length = self._sequence_length
        dim = self.head_dim
        grad_queries = [0.0] * (length * self.embedding_dim)
        grad_keys = [0.0] * (length * self.embedding_dim)
        grad_values = [0.0] * (length * self.embedding_dim)
        for head, (q, k, v, head_weights) in enumerate(self._head_cache):
            offset = head * dim
            grad_q = [0.0] * (length * dim)
            grad_k = [0.0] * (length * dim)
            grad_v = [0.0] * (length * dim)
            for position in range(length):
                output_grad = [grad_attended.data[position * self.embedding_dim + offset + index] for index in range(dim)]
                weights = head_weights[position]
                grad_weights = [sum(output_grad[index] * v.data[previous * dim + index] for index in range(dim)) for previous in range(length)]
                weighted_sum = sum(weights[previous] * grad_weights[previous] for previous in range(length))
                for previous in range(length):
                    if self.causal and previous > position:
                        continue
                    grad_score = weights[previous] * (grad_weights[previous] - weighted_sum)
                    for index in range(dim):
                        q_index = position * dim + index
                        k_index = previous * dim + index
                        grad_q[q_index] += grad_score * k.data[k_index] / math.sqrt(dim)
                        grad_k[k_index] += grad_score * q.data[q_index] / math.sqrt(dim)
                        grad_v[k_index] += weights[previous] * output_grad[index]
            for position in range(length):
                for index in range(dim):
                    target = position * self.embedding_dim + offset + index
                    source = position * dim + index
                    grad_queries[target] = grad_q[source]
                    grad_keys[target] = grad_k[source]
                    grad_values[target] = grad_v[source]
        shape = (length, self.embedding_dim)
        grad_q_input = self.query.backward(Tensor(grad_queries, shape=shape), accumulate=accumulate)
        grad_k_input = self.key.backward(Tensor(grad_keys, shape=shape), accumulate=accumulate)
        grad_v_input = self.value.backward(Tensor(grad_values, shape=shape), accumulate=accumulate)
        result = [grad_q_input.data[index] + grad_k_input.data[index] + grad_v_input.data[index] for index in range(length * self.embedding_dim)]
        return Tensor(result, shape=shape)
class FeedForward:
    """Red neuronal interna de dos capas para cada posición."""
    def __init__(self, embedding_dim, hidden_dim, seed=None):
        _validate_positive_integer(embedding_dim, "embedding_dim")
        _validate_positive_integer(hidden_dim, "hidden_dim")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        generator = random.Random(seed)
        self.first = Dense(
            embedding_dim,
            hidden_dim,
            activation="gelu",
            seed=generator.randrange(2**31),
        )
        self.second = Dense(
            hidden_dim,
            embedding_dim,
            activation="none",
            seed=generator.randrange(2**31),
        )
    def forward(self, inputs):
        """Expande, activa y proyecta nuevamente cada posición."""
        hidden = self.first.forward(inputs)
        return self.second.forward(hidden)
    def backward(self, output_gradients, accumulate=False):
        """Propaga gradientes por las dos capas densas."""
        hidden_gradients = self.second.backward(output_gradients, accumulate=accumulate)
        return self.first.backward(hidden_gradients, accumulate=accumulate)
class TransformerBlock:
    """Bloque Transformer con conexiones residuales y normalización."""
    def __init__(
        self,
        embedding_dim,
        num_heads,
        hidden_dim,
        causal=True,
        seed=None,
    ):
        _validate_positive_integer(embedding_dim, "embedding_dim")
        _validate_positive_integer(hidden_dim, "hidden_dim")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        generator = random.Random(seed)
        self.attention = MultiHeadSelfAttention(
            embedding_dim,
            num_heads,
            causal=causal,
            seed=generator.randrange(2**31),
        )
        self.norm1 = LayerNorm(embedding_dim)
        self.feed_forward = FeedForward(
            embedding_dim,
            hidden_dim,
            seed=generator.randrange(2**31),
        )
        self.norm2 = LayerNorm(embedding_dim)
    def forward(self, inputs):
        """Aplica atención, conexión residual, red interna y otra residual."""
        attended = self.attention.forward(inputs)
        output = self.norm1.forward(inputs + attended)
        transformed = self.feed_forward.forward(output)
        return self.norm2.forward(output + transformed)    
    def backward(self, output_gradients, accumulate=False):
        """Propaga gradientes acumulables por el bloque Transformer."""
        grad_residual = self.norm2.backward(output_gradients, accumulate=accumulate)
        grad_feed_forward = self.feed_forward.backward(grad_residual, accumulate=accumulate)
        grad_combined = grad_residual + grad_feed_forward
        grad_attention_input = self.norm1.backward(grad_combined, accumulate=accumulate)
        grad_attention = self.attention.backward(grad_attention_input, accumulate=accumulate)
        return grad_attention_input + grad_attention
class TransformerLanguageModel:
    """Modelo de lenguaje causal basado en bloques Transformer."""
    def __init__(
        self,
        vocab_size,
        embedding_dim=64,
        num_heads=4,
        hidden_dim=128,
        num_layers=2,
        max_length=512,
        seed=None,
    ):
        _validate_positive_integer(vocab_size, "vocab_size")
        _validate_positive_integer(embedding_dim, "embedding_dim")
        _validate_positive_integer(hidden_dim, "hidden_dim")
        _validate_positive_integer(num_layers, "num_layers")
        _validate_positive_integer(max_length, "max_length")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        if embedding_dim % num_heads != 0:
            raise ValueError(
                "embedding_dim debe ser divisible entre num_heads."
            )
        generator = random.Random(seed)
        self.vocab_size = vocab_size
        self.embedding_dim = embedding_dim
        self.max_length = max_length
        self.embedding = TokenEmbedding(
            vocab_size,
            embedding_dim,
            seed=generator.randrange(2**31),
        )
        self.position = PositionalEncoding(
            embedding_dim,
            max_length,
        )
        self.blocks = [
            TransformerBlock(
                embedding_dim,
                num_heads,
                hidden_dim,
                causal=True,
                seed=generator.randrange(2**31),
            )
            for _ in range(num_layers)
        ]
        self.final_norm = LayerNorm(embedding_dim)
        self.output = Dense(
            embedding_dim,
            vocab_size,
            activation="none",
            seed=generator.randrange(2**31),
        )
    def forward(self, token_ids):
        """Devuelve los logits de cada posición de la secuencia."""
        _validate_token_ids(token_ids, self.vocab_size)
        if len(token_ids) > self.max_length:
            raise ValueError("La secuencia supera max_length.")
        output = self.embedding.forward(token_ids)
        output = self.position.forward(output)
        for block in self.blocks:
            output = block.forward(output)
        output = self.final_norm.forward(output)
        return self.output.forward(output)    
    def backward(self, output_gradients, accumulate=False):
        """Propaga y acumula gradientes desde los logits hasta los embeddings."""
        if not isinstance(output_gradients, Tensor):
            raise TypeError("output_gradients debe ser un Tensor.")
        if not isinstance(accumulate, bool):
            raise TypeError("accumulate debe ser booleano.")
        if output_gradients.ndim != 2 or output_gradients.shape[1] != self.vocab_size:
            raise ValueError("Los gradientes deben tener una columna por token del vocabulario.")
        if output_gradients.shape[0] <= 0 or output_gradients.shape[0] > self.max_length:
            raise ValueError("La longitud de los gradientes no es válida.")
        grad = self.output.backward(output_gradients, accumulate=accumulate)
        grad = self.final_norm.backward(grad, accumulate=accumulate)
        for block in reversed(self.blocks):
            grad = block.backward(grad, accumulate=accumulate)
        grad = self.position.backward(grad)
        self.embedding.backward(grad, accumulate=accumulate)
        return None
    def zero_grad(self):
        """Reinicia todos los gradientes entrenables del modelo."""
        self.embedding.grad_weights = Tensor.zeros((self.vocab_size, self.embedding_dim))
        self.output.zero_grad()
        self.final_norm.grad_gamma = Tensor.zeros((self.embedding_dim,))
        self.final_norm.grad_beta = Tensor.zeros((self.embedding_dim,))
        for block in self.blocks:
            block.attention.query.zero_grad()
            block.attention.key.zero_grad()
            block.attention.value.zero_grad()
            block.attention.output.zero_grad()
            block.norm1.grad_gamma = Tensor.zeros((self.embedding_dim,))
            block.norm1.grad_beta = Tensor.zeros((self.embedding_dim,))
            block.feed_forward.first.zero_grad()
            block.feed_forward.second.zero_grad()
            block.norm2.grad_gamma = Tensor.zeros((self.embedding_dim,))
            block.norm2.grad_beta = Tensor.zeros((self.embedding_dim,))
    def probabilities(self, token_ids):
        """Devuelve las probabilidades del siguiente token."""
        logits = self.next_token_logits(token_ids)
        return softmax(Tensor(logits))
    def next_token_logits(self, token_ids):
        logits = self.forward(token_ids)
        start = (logits.shape[0] - 1) * self.vocab_size
        return Tensor(
            logits.data[start:start + self.vocab_size],
            shape=(self.vocab_size,),
        ).to_list()
    def predict_next(self, token_ids):
        """Devuelve el ID del token con mayor puntuación."""
        logits = self.next_token_logits(token_ids)
        return max(range(len(logits)), key=logits.__getitem__)
    def _parameter_bindings(self):
        """Relaciona cada parámetro entrenable con su gradiente."""
        bindings = [
            ("embedding.weights", self.embedding, "weights", "grad_weights"),
            ("final_norm.gamma", self.final_norm, "gamma", "grad_gamma"),
            ("final_norm.beta", self.final_norm, "beta", "grad_beta"),
            ("output.weights", self.output, "weights", "weight_gradients"),
            ("output.bias", self.output, "bias", "bias_gradients"),
        ]
        def add_dense(prefix, layer):
            bindings.append((f"{prefix}.weights", layer, "weights", "weight_gradients"))
            bindings.append((f"{prefix}.bias", layer, "bias", "bias_gradients"))
        def add_norm(prefix, layer):
            bindings.append((f"{prefix}.gamma", layer, "gamma", "grad_gamma"))
            bindings.append((f"{prefix}.beta", layer, "beta", "grad_beta"))
        for index, block in enumerate(self.blocks):
            prefix = f"blocks.{index}"
            add_dense(f"{prefix}.attention.query", block.attention.query)
            add_dense(f"{prefix}.attention.key", block.attention.key)
            add_dense(f"{prefix}.attention.value", block.attention.value)
            add_dense(f"{prefix}.attention.output", block.attention.output)
            add_norm(f"{prefix}.norm1", block.norm1)
            add_dense(f"{prefix}.feed_forward.first", block.feed_forward.first)
            add_dense(f"{prefix}.feed_forward.second", block.feed_forward.second)
            add_norm(f"{prefix}.norm2", block.norm2)
        return bindings
    def named_parameters(self):
        """Devuelve un diccionario con todos los parámetros entrenables."""
        return {
            name: getattr(owner, parameter_attribute)
            for name, owner, parameter_attribute, _ in self._parameter_bindings()
        }
    def apply_gradients(self, optimizers):
        """Actualiza todos los parámetros con optimizadores independientes."""
        if not isinstance(optimizers, dict):
            raise TypeError("optimizers debe ser un diccionario.")
        bindings = self._parameter_bindings()
        expected_names = {name for name, _, _, _ in bindings}
        if set(optimizers) != expected_names:
            raise ValueError("Debe proporcionarse un optimizador por cada parámetro.")
        if len({id(optimizer) for optimizer in optimizers.values()}) != len(optimizers):
            raise ValueError("Cada parámetro necesita una instancia de optimizador independiente.")
        updates = []
        for name, owner, parameter_attribute, gradient_attribute in bindings:
            parameter = getattr(owner, parameter_attribute)
            gradients = getattr(owner, gradient_attribute)
            optimizer = optimizers[name]
            if not isinstance(gradients, Tensor):
                raise RuntimeError(f"No hay gradientes disponibles para {name}.")
            if not callable(getattr(optimizer, "update", None)):
                raise TypeError(f"El optimizador de {name} debe tener update().")
            updated = optimizer.update(parameter, gradients)
            if not isinstance(updated, Tensor):
                raise TypeError(f"El optimizador de {name} no devolvió un Tensor.")
            if updated.shape != parameter.shape:
                raise ValueError(f"El optimizador cambió la forma de {name}.")
            updates.append((owner, parameter_attribute, updated))
        for owner, parameter_attribute, updated in updates:
            setattr(owner, parameter_attribute, updated)