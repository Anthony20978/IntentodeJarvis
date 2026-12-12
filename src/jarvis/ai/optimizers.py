import math
from jarvis.ai.tensor import Tensor
def _validate_parameters(parameters, gradients):
    if not isinstance(parameters, Tensor):
        raise TypeError("parameters debe ser un Tensor.")
    if not isinstance(gradients, Tensor):
        raise TypeError("gradients debe ser un Tensor.")
    if parameters.shape != gradients.shape:
        raise ValueError("Los parámetros y gradientes deben tener la misma forma.")
    if parameters.size == 0:
        raise ValueError("No se pueden actualizar tensores vacíos.")
def _validate_learning_rate(learning_rate):
    if (
        isinstance(learning_rate, bool)
        or not isinstance(learning_rate, (int, float))
        or not math.isfinite(learning_rate)
        or learning_rate <= 0
    ):
        raise ValueError("learning_rate debe ser un número positivo y finito.")
class SGD:
    """Optimizador de descenso de gradiente estocástico."""
    def __init__(self, learning_rate=0.01):
        _validate_learning_rate(learning_rate)
        self.learning_rate = float(learning_rate)
    def update(self, parameters, gradients):
        """Actualiza los parámetros utilizando sus gradientes."""
        _validate_parameters(parameters, gradients)
        return Tensor(
            [
                parameter - self.learning_rate * gradient
                for parameter, gradient in zip(parameters.data, gradients.data)
            ],
            parameters.shape
        )
class Momentum:
    """Optimizador SGD con acumulación de velocidad."""
    def __init__(self, learning_rate=0.01, momentum=0.9):
        _validate_learning_rate(learning_rate)
        if (
            isinstance(momentum, bool)
            or not isinstance(momentum, (int, float))
            or not math.isfinite(momentum)
            or not 0 <= momentum < 1
        ):
            raise ValueError("momentum debe estar entre 0 y 1.")
        self.learning_rate = float(learning_rate)
        self.momentum = float(momentum)
        self.velocity = None
    def update(self, parameters, gradients):
        """Actualiza los parámetros utilizando gradientes acumulados."""
        _validate_parameters(parameters, gradients)
        if self.velocity is None:
            self.velocity = Tensor.zeros(parameters.shape)
        elif self.velocity.shape != parameters.shape:
            raise ValueError("La forma de los parámetros cambió durante el entrenamiento.")
        self.velocity = Tensor(
            [
                self.momentum * velocity + gradient
                for velocity, gradient in zip(self.velocity.data, gradients.data)
            ],
            parameters.shape
        )
        return Tensor(
            [
                parameter - self.learning_rate * velocity
                for parameter, velocity in zip(parameters.data, self.velocity.data)
            ],
            parameters.shape
        )
class Adam:
    """Optimizador adaptativo Adam."""
    def __init__(
        self,
        learning_rate=0.001,
        beta1=0.9,
        beta2=0.999,
        epsilon=1e-8
    ):
        _validate_learning_rate(learning_rate)
        for name, value in (("beta1", beta1), ("beta2", beta2)):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value < 1
            ):
                raise ValueError(f"{name} debe estar entre 0 y 1.")
        if (
            isinstance(epsilon, bool)
            or not isinstance(epsilon, (int, float))
            or not math.isfinite(epsilon)
            or epsilon <= 0
        ):
            raise ValueError("epsilon debe ser positivo y finito.")
        self.learning_rate = float(learning_rate)
        self.beta1 = float(beta1)
        self.beta2 = float(beta2)
        self.epsilon = float(epsilon)
        self.first_moment = None
        self.second_moment = None
        self.step_count = 0
    def update(self, parameters, gradients):
        """Actualiza los parámetros usando momentos adaptativos."""
        _validate_parameters(parameters, gradients)
        if self.first_moment is None:
            self.first_moment = Tensor.zeros(parameters.shape)
            self.second_moment = Tensor.zeros(parameters.shape)
        elif (
            self.first_moment.shape != parameters.shape
            or self.second_moment.shape != parameters.shape
        ):
            raise ValueError("La forma de los parámetros cambió durante el entrenamiento.")
        self.step_count += 1
        self.first_moment = Tensor(
            [
                self.beta1 * old + (1.0 - self.beta1) * gradient
                for old, gradient in zip(self.first_moment.data, gradients.data)
            ],
            parameters.shape
        )
        self.second_moment = Tensor(
            [
                self.beta2 * old + (1.0 - self.beta2) * gradient * gradient
                for old, gradient in zip(self.second_moment.data, gradients.data)
            ],
            parameters.shape
        )
        corrected_first = [
            value / (1.0 - self.beta1 ** self.step_count)
            for value in self.first_moment.data
        ]
        corrected_second = [
            value / (1.0 - self.beta2 ** self.step_count)
            for value in self.second_moment.data
        ]
        return Tensor(
            [
                parameter - self.learning_rate * first / (math.sqrt(second) + self.epsilon)
                for parameter, first, second in zip(
                    parameters.data,
                    corrected_first,
                    corrected_second
                )
            ],
            parameters.shape
        )