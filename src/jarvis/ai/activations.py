import math
from jarvis.ai.tensor import Tensor
def _validate_tensor(tensor):
    if not isinstance(tensor, Tensor):
        raise TypeError("Se esperaba un objeto Tensor.")
def relu(tensor):
    """Aplica ReLU: convierte los valores negativos en cero."""
    _validate_tensor(tensor)
    return tensor.map(lambda x: max(0.0, x))
def relu_derivative(tensor):
    """Calcula la derivada de ReLU respecto a sus valores de entrada."""
    _validate_tensor(tensor)
    return tensor.map(lambda x: 1.0 if x > 0 else 0.0)
def sigmoid(tensor):
    """Aplica la función sigmoide de forma numéricamente estable."""
    _validate_tensor(tensor)
    def calculate(x):
        if x >= 0:
            return 1.0 / (1.0 + math.exp(-x))
        exp_x = math.exp(x)
        return exp_x / (1.0 + exp_x)
    return tensor.map(calculate)
def sigmoid_derivative(tensor):
    """Calcula la derivada de sigmoid usando su resultado."""
    result = sigmoid(tensor)
    return result.map(lambda x: x * (1.0 - x))
def tanh(tensor):
    """Aplica la tangente hiperbólica."""
    _validate_tensor(tensor)
    return tensor.map(math.tanh)
def tanh_derivative(tensor):
    """Calcula la derivada de tanh respecto a sus valores de entrada."""
    result = tanh(tensor)
    return result.map(lambda x: 1.0 - x * x)
def gelu(tensor):
    """Aplica GELU usando la función de error."""
    _validate_tensor(tensor)
    factor = math.sqrt(2.0)
    return tensor.map(
        lambda x: 0.5 * x * (1.0 + math.erf(x / factor))
    )
def gelu_derivative(tensor):
    """Calcula la derivada exacta de GELU."""
    _validate_tensor(tensor)
    sqrt_two = math.sqrt(2.0)
    sqrt_two_pi = math.sqrt(2.0 * math.pi)
    def calculate(x):
        erf_value = math.erf(x / sqrt_two)
        gaussian = math.exp(-(x * x) / 2.0)
        return (
            0.5 * (1.0 + erf_value)
            + x * gaussian / sqrt_two_pi
        )
    return tensor.map(calculate)
def _softmax_groups(tensor):
    _validate_tensor(tensor)
    if tensor.ndim == 0:
        raise ValueError("Softmax necesita al menos una dimensión.")
    width = tensor.shape[-1]
    if width == 0:
        raise ValueError("Softmax no admite dimensiones vacías.")
    return width, [
        tensor.data[i:i + width]
        for i in range(0, tensor.size, width)
    ]
def softmax(tensor):
    """Aplica softmax sobre la última dimensión del tensor."""
    width, groups = _softmax_groups(tensor)
    result = []
    for group in groups:
        maximum = max(group)
        exponentials = [math.exp(x - maximum) for x in group]
        total = sum(exponentials)
        result.extend(x / total for x in exponentials)
    return Tensor(result, tensor.shape)
def softmax_jacobian(tensor):
    """
    Calcula la matriz Jacobiana de softmax para cada grupo
    de la última dimensión.
    """
    width, groups = _softmax_groups(tensor)
    result = []
    for group in groups:
        maximum = max(group)
        exponentials = [math.exp(x - maximum) for x in group]
        total = sum(exponentials)
        probabilities = [x / total for x in exponentials]
        for i in range(width):
            for j in range(width):
                if i == j:
                    value = probabilities[i] * (1.0 - probabilities[i])
                else:
                    value = -probabilities[i] * probabilities[j]
                result.append(value)
    return Tensor(result, tensor.shape[:-1] + (width, width))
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