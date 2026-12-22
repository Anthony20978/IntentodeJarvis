import math
from jarvis.ai.tensor import Tensor, _get_backend
def _validate_tensor(tensor):
    if not isinstance(tensor, Tensor):
        raise TypeError("Se esperaba un objeto Tensor.")
def _is_torch_backend(backend):
    return hasattr(backend, "Tensor") and hasattr(backend, "device")
def _backend_max(backend, values, axis, keepdims=True):
    if _is_torch_backend(backend):
        return backend.max(values, dim=axis, keepdim=keepdims).values
    return backend.max(values, axis=axis, keepdims=keepdims)
def _backend_sum(backend, values, axis, keepdims=True):
    if _is_torch_backend(backend):
        return backend.sum(values, dim=axis, keepdim=keepdims)
    return backend.sum(values, axis=axis, keepdims=keepdims)
def _erf_backend(backend, values):
    absolute = backend.abs(values)
    t = 1.0 / (1.0 + 0.3275911 * absolute)
    polynomial = (
        (((1.061405429 * t - 1.453152027) * t + 1.421413741) * t
        - 0.284496736) * t + 0.254829592
    ) * t
    result = 1.0 - polynomial * backend.exp(-(values * values))
    return backend.where(values >= 0, result, -result)
def relu(tensor):
    """Aplica ReLU."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is not None:
        return Tensor(
            backend.maximum(tensor.data, backend.zeros_like(tensor.data)),
            tensor.shape,
        )
    return tensor.map(lambda x: max(0.0, x))
def relu_derivative(tensor):
    """Calcula la derivada de ReLU."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is not None:
        return Tensor(backend.where(tensor.data > 0, 1.0, 0.0), tensor.shape)
    return tensor.map(lambda x: 1.0 if x > 0 else 0.0)
def sigmoid(tensor):
    """Aplica sigmoid de forma numéricamente estable."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is None:
        def calculate(x):
            if x >= 0:
                return 1.0 / (1.0 + math.exp(-x))
            exp_x = math.exp(x)
            return exp_x / (1.0 + exp_x)
        return tensor.map(calculate)
    values = tensor.data
    if _is_torch_backend(backend):
        return Tensor(backend.sigmoid(values), tensor.shape)
    result = backend.empty_like(values)
    positive = values >= 0
    result[positive] = 1.0 / (1.0 + backend.exp(-values[positive]))
    exp_values = backend.exp(values[~positive])
    result[~positive] = exp_values / (1.0 + exp_values)
    return Tensor(result, tensor.shape)
def sigmoid_derivative(tensor):
    """Calcula la derivada de sigmoid."""
    result = sigmoid(tensor)
    backend = _get_backend()
    if backend is not None:
        return Tensor(result.data * (1.0 - result.data), result.shape)
    return result.map(lambda x: x * (1.0 - x))
def tanh(tensor):
    """Aplica tangente hiperbólica."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is not None:
        return Tensor(backend.tanh(tensor.data), tensor.shape)
    return tensor.map(math.tanh)
def tanh_derivative(tensor):
    """Calcula la derivada de tanh."""
    result = tanh(tensor)
    backend = _get_backend()
    if backend is not None:
        return Tensor(1.0 - result.data * result.data, result.shape)
    return result.map(lambda x: 1.0 - x * x)
def gelu(tensor):
    """Aplica GELU mediante operaciones vectorizadas."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is None:
        factor = math.sqrt(2.0)
        return tensor.map(
            lambda x: 0.5 * x * (1.0 + math.erf(x / factor))
        )
    values = tensor.data
    erf_values = _erf_backend(backend, values / math.sqrt(2.0))
    result = 0.5 * values * (1.0 + erf_values)
    return Tensor(result, tensor.shape)
def gelu_derivative(tensor):
    """Calcula la derivada de GELU."""
    _validate_tensor(tensor)
    backend = _get_backend()
    if backend is None:
        sqrt_two = math.sqrt(2.0)
        sqrt_two_pi = math.sqrt(2.0 * math.pi)
        def calculate(x):
            erf_value = math.erf(x / sqrt_two)
            gaussian = math.exp(-(x * x) / 2.0)
            return 0.5 * (1.0 + erf_value) + x * gaussian / sqrt_two_pi
        return tensor.map(calculate)
    values = tensor.data
    erf_values = _erf_backend(backend, values / math.sqrt(2.0))
    gaussian = backend.exp(-(values * values) / 2.0)
    result = (
        0.5 * (1.0 + erf_values)
        + values * gaussian / math.sqrt(2.0 * math.pi)
    )
    return Tensor(result, tensor.shape)
def _softmax_groups(tensor):
    _validate_tensor(tensor)
    if tensor.ndim == 0:
        raise ValueError("Softmax necesita al menos una dimensión.")
    width = tensor.shape[-1]
    if width == 0:
        raise ValueError("Softmax no admite dimensiones vacías.")
    return width
def softmax(tensor):
    """Aplica softmax sobre la última dimensión."""
    width = _softmax_groups(tensor)
    backend = _get_backend()
    if backend is not None:
        values = tensor.data.reshape(-1, width)
        shifted = values - _backend_max(backend, values, axis=1)
        exponentials = backend.exp(shifted)
        probabilities = exponentials / _backend_sum(
            backend, exponentials, axis=1
        )
        return Tensor(probabilities.reshape(tensor.shape), tensor.shape)
    result = []
    for start in range(0, tensor.size, width):
        group = tensor.data[start:start + width]
        maximum = max(group)
        exponentials = [math.exp(x - maximum) for x in group]
        total = sum(exponentials)
        result.extend(x / total for x in exponentials)
    return Tensor(result, tensor.shape)
def softmax_jacobian(tensor):
    """Calcula la matriz Jacobiana de softmax."""
    width = _softmax_groups(tensor)
    backend = _get_backend()
    if backend is not None:
        probabilities = softmax(tensor).data.reshape(-1, width)
        outer = (
            probabilities[:, :, None] *
            probabilities[:, None, :]
        )
        if _is_torch_backend(backend):
            identity = backend.eye(
                width,
                dtype=probabilities.dtype,
                device=probabilities.device,
            )
        else:
            identity = backend.eye(width)
        diagonal = probabilities[:, :, None] * identity[None, :, :]
        result = diagonal - outer
        shape = tensor.shape[:-1] + (width, width)
        return Tensor(result.reshape(shape), shape)
    probabilities = softmax(tensor).data
    result = []
    for start in range(0, tensor.size, width):
        group = probabilities[start:start + width]
        for i in range(width):
            for j in range(width):
                if i == j:
                    result.append(group[i] * (1.0 - group[i]))
                else:
                    result.append(-group[i] * group[j])
    shape = tensor.shape[:-1] + (width, width)
    return Tensor(result, shape)
_ACTIVATIONS = {
    "relu": (relu, relu_derivative),
    "sigmoid": (sigmoid, sigmoid_derivative),
    "tanh": (tanh, tanh_derivative),
    "gelu": (gelu, gelu_derivative),
}
def apply_activation(name, tensor):
    """Selecciona y aplica una función de activación por nombre."""
    if not isinstance(name, str):
        raise TypeError("El nombre de la activación debe ser texto.")
    name = name.lower()
    if name == "softmax":
        return softmax(tensor)
    if name not in _ACTIVATIONS:
        raise ValueError(f"Activación desconocida: {name}")
    return _ACTIVATIONS[name][0](tensor)
def activation_derivative(name, tensor):
    """
    Calcula la derivada elemento a elemento de una activación.
    Para softmax se debe utilizar softmax_jacobian().
    """
    if not isinstance(name, str):
        raise TypeError("El nombre de la activación debe ser texto.")
    name = name.lower()
    if name == "softmax":
        raise ValueError(
            "Softmax tiene una derivada matricial. "
            "Utiliza softmax_jacobian()."
        )
    if name not in _ACTIVATIONS:
        raise ValueError(f"Activación desconocida: {name}")
    return _ACTIVATIONS[name][1](tensor)