import math
from jarvis.ai.tensor import Tensor, _get_backend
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
def _scalar(value):
    return value.item() if hasattr(value, "item") else value
def mean_squared_error(predictions, targets):
    """Calcula el error cuadrático medio entre dos tensores."""
    _validate_same_shape(predictions, targets)
    backend = _get_backend()
    if backend is not None:
        differences = predictions.data - targets.data
        return _scalar(backend.sum(differences * differences) / predictions.size)
    total = sum(
        (prediction - target) ** 2
        for prediction, target in zip(predictions.data, targets.data)
    )
    return total / predictions.size
def mean_squared_error_gradient(predictions, targets):
    """Calcula el gradiente del error cuadrático medio."""
    _validate_same_shape(predictions, targets)
    factor = 2.0 / predictions.size
    backend = _get_backend()
    if backend is not None:
        values = factor * (predictions.data - targets.data)
        return Tensor(values, predictions.shape)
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
def _softmax_and_logsumexp(matrix, backend):
    is_torch = hasattr(backend, "Tensor") and hasattr(backend, "device")
    if is_torch:
        maximum = backend.max(matrix, dim=1, keepdim=True).values
        totals_axis = {"dim": 1, "keepdim": True}
    else:
        maximum = backend.max(matrix, axis=1, keepdims=True)
        totals_axis = {"axis": 1, "keepdims": True}
    exponentials = backend.exp(matrix - maximum)
    totals = backend.sum(exponentials, **totals_axis)
    probabilities = exponentials / totals
    log_sum_exp = maximum.reshape(-1) + backend.log(totals.reshape(-1))
    return probabilities, log_sum_exp
def cross_entropy(logits, targets, return_tensor=False):
    """Calcula la entropía cruzada directamente desde los logits."""
    width, batch_size = _validate_logits(logits)
    targets = _normalize_targets(targets, batch_size, width)
    backend = _get_backend()
    if backend is not None:
        matrix = logits.data.reshape(batch_size, width)
        if hasattr(backend, "Tensor") and hasattr(backend, "device"):
            target_indices = backend.tensor(targets, dtype=backend.long, device=matrix.device)
        else:
            target_indices = backend.asarray(targets, dtype=backend.int64)
        probabilities, log_sum_exp = _softmax_and_logsumexp(matrix, backend)
        correct_logits = matrix[backend.arange(batch_size), target_indices]
        loss = backend.mean(log_sum_exp - correct_logits)
        return loss if return_tensor else _scalar(loss)
    total_loss = 0.0
    for row, target in enumerate(targets):
        start = row * width
        group = logits.data[start:start + width]
        maximum = max(group)
        log_sum_exp = maximum + math.log(sum(math.exp(value - maximum) for value in group))
        total_loss += log_sum_exp - group[target]
    return total_loss / batch_size
def cross_entropy_gradient(logits, targets):
    """Calcula el gradiente de softmax + cross-entropy respecto a los logits."""
    width, batch_size = _validate_logits(logits)
    targets = _normalize_targets(targets, batch_size, width)
    backend = _get_backend()
    if backend is not None:
        matrix = logits.data.reshape(batch_size, width)
        if hasattr(backend, "Tensor") and hasattr(backend, "device"):
            target_indices = backend.tensor(
                targets,
                dtype=backend.long,
                device=matrix.device,
            )
        else:
            target_indices = backend.asarray(targets, dtype=backend.int64)
        probabilities, _ = _softmax_and_logsumexp(matrix, backend)
        probabilities[backend.arange(batch_size), target_indices] -= 1.0
        probabilities /= batch_size
        return Tensor(probabilities.reshape(logits.shape), logits.shape)
    gradients = []
    for row, target in enumerate(targets):
        start = row * width
        group = logits.data[start:start + width]
        maximum = max(group)
        exponentials = [math.exp(value - maximum) for value in group]
        total = sum(exponentials)
        for column, exponential in enumerate(exponentials):
            probability = exponential / total
            expected = 1.0 if column == target else 0.0
            gradients.append((probability - expected) / batch_size)
    return Tensor(gradients, logits.shape)