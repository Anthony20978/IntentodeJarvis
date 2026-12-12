import math
from jarvis.ai.tensor import Tensor
def _validate_tensor(tensor, name):
    if not isinstance(tensor, Tensor):
        raise TypeError(f"{name} debe ser un objeto Tensor.")
def _validate_same_shape(predictions, targets):
    _validate_tensor(predictions, "predictions")
    _validate_tensor(targets, "targets")
    if predictions.shape != targets.shape:
        raise ValueError("Las predicciones y los objetivos deben tener la misma forma.")
    if predictions.size == 0:
        raise ValueError("No se puede calcular una pérdida con tensores vacíos.")
def mean_squared_error(predictions, targets):
    """Calcula el error cuadrático medio entre dos tensores."""
    _validate_same_shape(predictions, targets)
    total = 0.0
    for prediction, target in zip(predictions.data, targets.data):
        difference = prediction - target
        total += difference ** 2
    return total / predictions.size
def mean_squared_error_gradient(predictions, targets):
    """Calcula el gradiente del error cuadrático medio respecto a las predicciones."""
    _validate_same_shape(predictions, targets)
    factor = 2.0 / predictions.size
    values = [
        factor * (prediction - target)
        for prediction, target in zip(predictions.data, targets.data)
    ]
    return Tensor(values, predictions.shape)
def _validate_logits(logits):
    _validate_tensor(logits, "logits")
    if logits.ndim < 1:
        raise ValueError("Los logits deben tener al menos una dimensión.")
    width = logits.shape[-1]
    if width == 0:
        raise ValueError("La dimensión de clases no puede estar vacía.")
    batch_size = math.prod(logits.shape[:-1])
    if batch_size == 0:
        raise ValueError("No se puede calcular una pérdida con un lote vacío.")
    return width, batch_size
def _normalize_targets(targets, batch_size, width):
    if isinstance(targets, int) and not isinstance(targets, bool):
        targets = [targets]
    if not isinstance(targets, (list, tuple)):
        raise TypeError("targets debe ser un ID o una lista/tupla de IDs.")
    if len(targets) != batch_size:
        raise ValueError(
            f"Se esperaban {batch_size} objetivos, pero se recibieron {len(targets)}."
        )
    for target in targets:
        if not isinstance(target, int) or isinstance(target, bool):
            raise TypeError("Cada objetivo debe ser un ID entero.")
        if target < 0 or target >= width:
            raise ValueError(f"ID de objetivo fuera de rango: {target}.")
    return targets
def cross_entropy(logits, targets):
    """
    Calcula la entropía cruzada a partir de logits.
    Cada objetivo es el índice de la clase correcta.
    """
    width, batch_size = _validate_logits(logits)
    targets = _normalize_targets(targets, batch_size, width)
    total_loss = 0.0
    for row, target in enumerate(targets):
        start = row * width
        group = logits.data[start:start + width]
        maximum = max(group)
        log_sum_exp = maximum + math.log(
            sum(math.exp(value - maximum) for value in group)
        )
        total_loss += log_sum_exp - group[target]
    return total_loss / batch_size
def cross_entropy_gradient(logits, targets):
    """
    Calcula el gradiente de softmax + cross-entropy respecto a los logits.
    Devuelve (probabilidades - objetivo_one_hot) / tamaño_del_lote.
    """
    width, batch_size = _validate_logits(logits)
    targets = _normalize_targets(targets, batch_size, width)
    gradients = []
    for row, target in enumerate(targets):
        start = row * width
        group = logits.data[start:start + width]
        maximum = max(group)
        exponentials = [
            math.exp(value - maximum)
            for value in group
        ]
        total = sum(exponentials)
        for column, exponential in enumerate(exponentials):
            probability = exponential / total
            expected = 1.0 if column == target else 0.0
            gradients.append((probability - expected) / batch_size)
    return Tensor(gradients, logits.shape)