import math
import random
from jarvis.ai.tensor import Tensor, _get_backend
from jarvis.ai.losses import cross_entropy, cross_entropy_gradient
from jarvis.ai.optimizers import SGD, Momentum, Adam
_OPTIMIZERS = {"sgd": SGD, "momentum": Momentum, "adam": Adam}
def _validate_positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value <= 0:
        raise ValueError(f"{name} debe ser mayor que cero.")
def _validate_dataset(dataset, vocab_size, max_length):
    if not isinstance(dataset, (list, tuple)):
        raise TypeError("dataset debe ser una lista o tupla de secuencias.")
    if not dataset:
        raise ValueError("El dataset no puede estar vacío.")
    normalized = []
    for index, sequence in enumerate(dataset):
        if not isinstance(sequence, (list, tuple)):
            raise TypeError(f"La secuencia {index} debe ser una lista o tupla.")
        if len(sequence) < 2:
            raise ValueError(f"La secuencia {index} necesita al menos dos tokens.")
        if len(sequence) - 1 > max_length:
            raise ValueError(f"La secuencia {index} supera max_length.")
        for token_id in sequence:
            if isinstance(token_id, bool) or not isinstance(token_id, int):
                raise TypeError("Los IDs de tokens deben ser enteros.")
            if token_id < 0 or token_id >= vocab_size:
                raise ValueError(f"ID de token fuera del vocabulario: {token_id}.")
        normalized.append(list(sequence))
    return normalized
def _flatten_values(values):
    if hasattr(values, "tolist"):
        values = values.tolist()
    if isinstance(values, (list, tuple)):
        result = []
        for value in values:
            result.extend(_flatten_values(value))
        return result
    return [values]
class TransformerTrainer:
    """Entrena un Transformer causal mediante mini-batches."""
    def __init__(self, model, optimizer="adam", learning_rate=0.001, optimizer_kwargs=None, seed=None, max_grad_norm=None):
        if not callable(getattr(model, "forward", None)) or not callable(getattr(model, "backward", None)):
            raise TypeError("model debe implementar forward() y backward().")
        if not callable(getattr(model, "zero_grad", None)) or not callable(getattr(model, "named_parameters", None)):
            raise TypeError("model debe implementar zero_grad() y named_parameters().")
        if not callable(getattr(model, "apply_gradients", None)):
            raise TypeError("model debe implementar apply_gradients().")
        if not isinstance(optimizer, str):
            raise TypeError("optimizer debe ser 'sgd', 'momentum' o 'adam'.")
        optimizer = optimizer.lower().strip()
        if optimizer not in _OPTIMIZERS:
            raise ValueError(f"Optimizador no soportado: {optimizer}.")
        if isinstance(learning_rate, bool) or not isinstance(learning_rate, (int, float)) or not math.isfinite(learning_rate) or learning_rate <= 0:
            raise ValueError("learning_rate debe ser positivo y finito.")
        if max_grad_norm is not None:
            if isinstance(max_grad_norm, bool) or not isinstance(max_grad_norm, (int, float)) or not math.isfinite(max_grad_norm) or max_grad_norm <= 0:
                raise ValueError("max_grad_norm debe ser positivo y finito, o None.")
        if optimizer_kwargs is None:
            optimizer_kwargs = {}
        if not isinstance(optimizer_kwargs, dict):
            raise TypeError("optimizer_kwargs debe ser un diccionario.")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise TypeError("seed debe ser un entero o None.")
        self.model = model
        self.optimizer_name = optimizer
        self.learning_rate = float(learning_rate)
        self.optimizer_kwargs = dict(optimizer_kwargs)
        self.seed = seed
        self._random = random.Random(seed)
        self.optimizers = self._create_optimizers()
        self.history = []
        self.start_epoch = 0
        self.max_grad_norm = None if max_grad_norm is None else float(max_grad_norm)
    def _clip_gradients(self):
        """Limita la norma L2 global manteniendo los gradientes en el dispositivo."""
        if self.max_grad_norm is None:
            return
        backend = _get_backend()
        bindings = self.model._parameter_bindings()
        gradients = []
        squared_norm = None
        for _, owner, _, gradient_attribute in bindings:
            gradient = getattr(owner, gradient_attribute)
            if not isinstance(gradient, Tensor):
                raise TypeError(f"El gradiente {gradient_attribute} debe ser un Tensor.")
            gradients.append((owner, gradient_attribute, gradient))
            if backend is not None:
                value = backend.sum(gradient.data * gradient.data)
            else:
                value = sum(item * item for item in gradient.data)
            squared_norm = value if squared_norm is None else squared_norm + value
        if squared_norm is None:
            return
        if backend is None:
            global_norm = math.sqrt(squared_norm)
            if global_norm <= self.max_grad_norm:
                return
            scale = self.max_grad_norm / global_norm
        elif hasattr(backend, "Tensor") and hasattr(backend, "device"):
            global_norm = backend.sqrt(squared_norm)
            scale = backend.clamp(self.max_grad_norm / (global_norm + 1e-12), max=1.0)
        else:
            global_norm = backend.sqrt(squared_norm)
            scale = backend.minimum(1.0, self.max_grad_norm / (global_norm + 1e-12))
        for owner, attribute, gradient in gradients:
            if backend is not None:
                scaled = gradient.data * scale
                result = Tensor._from_array(scaled, gradient.shape)
            else:
                result = Tensor([value * scale for value in gradient.data], gradient.shape)
            setattr(owner, attribute, result)
    def _create_optimizers(self):
        optimizer_class = _OPTIMIZERS[self.optimizer_name]
        kwargs = dict(self.optimizer_kwargs)
        if "learning_rate" in kwargs:
            raise ValueError("Usa learning_rate en lugar de incluirlo en optimizer_kwargs.")
        kwargs["learning_rate"] = self.learning_rate
        return {
            name: optimizer_class(**kwargs)
            for name in self.model.named_parameters()
        }
    def _prepare_dataset(self, dataset):
        """Valida datasets normales o instancias de TransformerDataset."""
        if isinstance(dataset, (list, tuple)):
            return _validate_dataset(
                dataset,
                self.model.vocab_size,
                self.model.max_length,
            )
        if not callable(getattr(dataset, "to_list", None)):
            raise TypeError(
                "dataset debe ser una lista, tupla o TransformerDataset."
            )
        if not hasattr(dataset, "vocabulary") or not hasattr(dataset, "max_length"):
            raise TypeError("El TransformerDataset no tiene los atributos necesarios.")
        if len(dataset.vocabulary) != self.model.vocab_size:
            raise ValueError("El vocabulario del dataset no coincide con el modelo.")
        if dataset.max_length > self.model.max_length:
            raise ValueError("El max_length del dataset supera el del modelo.")
        sequences = dataset.to_list()
        return _validate_dataset(
            sequences,
            self.model.vocab_size,
            self.model.max_length,
        )
    @staticmethod
    def _token_count(sequences):
        return sum(len(sequence) - 1 for sequence in sequences)
    def _sequence_loss(self, sequence):
        inputs = sequence[:-1]
        targets = sequence[1:]
        logits = self.model.forward(inputs)
        return cross_entropy(logits, targets, return_tensor=True), logits, targets
    def train_batch(self, batch):
        """Entrena un mini-batch y realiza una sola actualización."""
        sequences = self._prepare_dataset(batch)
        total_tokens = self._token_count(sequences)
        self.model.zero_grad()
        total_loss = None
        for sequence in sequences:
            loss, logits, targets = self._sequence_loss(sequence)
            weighted_loss = loss * len(targets)
            total_loss = weighted_loss if total_loss is None else total_loss + weighted_loss
            gradients = cross_entropy_gradient(logits, targets)
            scale = len(targets) / total_tokens
            backend = _get_backend()
            if backend is not None:
                gradients = Tensor._from_array(gradients.data * scale, gradients.shape)
            else:
                gradients = Tensor([value * scale for value in gradients.data], gradients.shape)
            self.model.backward(gradients, accumulate=True)
        self._clip_gradients()
        self.model.apply_gradients(self.optimizers)
        if hasattr(total_loss, "item"):
            total_loss = total_loss.item()
        return total_loss / total_tokens
    def evaluate(self, dataset):
        """Calcula la pérdida promedio por token sin actualizar parámetros."""
        sequences = self._prepare_dataset(dataset)
        total_tokens = self._token_count(sequences)
        total_loss = None
        for sequence in sequences:
            loss, _, targets = self._sequence_loss(sequence)
            weighted_loss = loss * len(targets)
        total_loss = weighted_loss if total_loss is None else total_loss + weighted_loss
        if hasattr(total_loss, "item"):
            total_loss = total_loss.item()
        return total_loss / total_tokens
    def fit(
        self,
        dataset,
        epochs=1,
        batch_size=1,
        shuffle=True,
        validation_data=None,
        checkpoint_name=None,
        checkpoint_every=1,
        verbose=False,
    ):
        """Entrena o reanuda el modelo durante varias épocas."""
        _validate_positive_integer(epochs, "epochs")
        _validate_positive_integer(batch_size, "batch_size")
        _validate_positive_integer(checkpoint_every, "checkpoint_every")
        if not isinstance(verbose,bool):
            raise ValueError("verbose debe ser booleano")
        if not isinstance(shuffle, bool):
            raise TypeError("shuffle debe ser booleano.")
        if checkpoint_name is not None:
            if not isinstance(checkpoint_name, str) or not checkpoint_name.strip():
                raise ValueError("checkpoint_name debe ser una cadena no vacía.")
            from jarvis.ai.transformer_checkpoint import save_checkpoint
        sequences = self._prepare_dataset(dataset)
        validation = None if validation_data is None else self._prepare_dataset(validation_data)
        if isinstance(self.start_epoch, bool) or not isinstance(self.start_epoch, int) or self.start_epoch < 0:
            raise ValueError("start_epoch debe ser un entero mayor o igual a cero.")
        self.history = list(self.history)
        target_epoch = self.start_epoch + epochs
        for epoch in range(self.start_epoch, target_epoch):
            current = list(sequences)
            if shuffle:
                self._random.shuffle(current)
            total_loss = 0.0
            total_tokens = self._token_count(current)
            for start in range(0, len(current), batch_size):
                batch = current[start:start + batch_size]
                batch_loss = self.train_batch(batch)
                total_loss += batch_loss * self._token_count(batch)
            record = {
                "epoch": epoch + 1,
                "loss": total_loss / total_tokens,
                "validation_loss": None if validation is None else self.evaluate(validation),
            }
            self.history.append(record)
            self.start_epoch = epoch + 1
            if verbose:
                message = (
                    f"Época {self.start_epoch}/{target_epoch} "
                    f"- Pérdida: {record['loss']:.6f}"
                )
                if record["validation_loss"] is not None:
                    message += f" - Validación: {record['validation_loss']:.6f}"
                print(message)
            if checkpoint_name is not None and self.start_epoch % checkpoint_every == 0:
                save_checkpoint(
                    self.model,
                    checkpoint_name.strip(),
                    trainer=self,
                    epoch=self.start_epoch,
                )
            if verbose and checkpoint_name is not None and self.start_epoch % checkpoint_every == 0:
                print("  Checkpoint guardado.")
        return list(self.history)