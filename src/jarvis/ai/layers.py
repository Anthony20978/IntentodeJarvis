import math
import random
from jarvis.ai.tensor import Tensor
from jarvis.ai.activations import apply_activation, activation_derivative
_SUPPORTED_ACTIVATIONS = {
    "none",
    "relu",
    "sigmoid",
    "tanh",
    "gelu",
}
def _validate_positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value <= 0:
        raise ValueError(f"{name} debe ser mayor que cero.")
def _validate_tensor(value, name):
    if not isinstance(value, Tensor):
        raise TypeError(f"{name} debe ser un Tensor.")
class Dense:
    """
    Capa neuronal totalmente conectada.
    La entrada y la salida son matrices 2D:
        entrada: (batch_size, input_size)
        salida:  (batch_size, output_size)
    """
    def __init__(
        self,
        input_size,
        output_size,
        activation="relu",
        seed=None,
    ):
        _validate_positive_integer(input_size, "input_size")
        _validate_positive_integer(output_size, "output_size")
        if not isinstance(activation, str):
            raise TypeError("activation debe ser un texto.")
        activation = activation.lower().strip()
        if activation not in _SUPPORTED_ACTIVATIONS:
            raise ValueError(
                f"Activación no soportada: {activation}. "
                f"Opciones: {sorted(_SUPPORTED_ACTIVATIONS)}"
            )
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        self.input_size = input_size
        self.output_size = output_size
        self.activation = activation
        # Inicialización Xavier/Glorot uniforme.
        generator = random.Random(seed)
        limit = math.sqrt(6.0 / (input_size + output_size))
        self.weights = Tensor(
            [
                generator.uniform(-limit, limit)
                for _ in range(input_size * output_size)
            ],
            shape=(input_size, output_size),
        )
        self.bias = Tensor.zeros((output_size,))
        # Gradientes calculados durante backward.
        self.weight_gradients = None
        self.bias_gradients = None
        # Caché temporal para la retropropagación.
        self._last_input = None
        self._last_z = None
    def forward(self, inputs):
        """
        Calcula la salida de la capa.
        1. Multiplica las entradas por los pesos.
        2. Suma el sesgo a cada fila.
        3. Aplica la función de activación.
        """
        _validate_tensor(inputs, "inputs")
        if inputs.ndim != 2:
            raise ValueError("La entrada debe ser una matriz 2D.")
        batch_size, input_size = inputs.shape
        if batch_size <= 0:
            raise ValueError("El lote no puede estar vacío.")
        if input_size != self.input_size:
            raise ValueError(
                f"Se esperaban {self.input_size} entradas por muestra, "
                f"pero se recibieron {input_size}."
            )
        # Producto matricial: (batch, input) @ (input, output).
        z = inputs.matmul(self.weights)
        # Suma manual del sesgo porque Tensor no implementa broadcasting.
        values = []
        for row in range(batch_size):
            for column in range(self.output_size):
                position = row * self.output_size + column
                values.append(
                    z.data[position] + self.bias.data[column]
                )
        z = Tensor(values, shape=(batch_size, self.output_size))
        # Guardamos los datos necesarios para backward.
        self._last_input = inputs
        self._last_z = z
        if self.activation == "none":
            return z
        return apply_activation(self.activation, z)
    def backward(self, output_gradients):
        """
        Propaga el gradiente hacia atrás.
        Calcula:
            dZ = dSalida * derivada(activación)
            dW = entrada.T @ dZ
            db = suma de dZ por columna
            dEntrada = dZ @ pesos.T
        Devuelve el gradiente que corresponde a la capa anterior.
        """
        _validate_tensor(output_gradients, "output_gradients")
        if self._last_input is None or self._last_z is None:
            raise RuntimeError(
                "Debes ejecutar forward antes de backward."
            )
        expected_shape = (
            self._last_input.shape[0],
            self.output_size,
        )
        if output_gradients.shape != expected_shape:
            raise ValueError(
                f"Se esperaba un gradiente con forma {expected_shape}, "
                f"pero se recibió {output_gradients.shape}."
            )
        if self.activation == "none":
            activation_gradients = Tensor.ones(self._last_z.shape)
        else:
            activation_gradients = activation_derivative(
                self.activation,
                self._last_z,
            )
        # Regla de la cadena.
        dz = output_gradients * activation_gradients
        # Gradiente de los pesos.
        self.weight_gradients = (
            self._last_input.transpose().matmul(dz)
        )
        # Gradiente de los sesgos: suma de cada columna.
        batch_size = dz.shape[0]
        bias_values = []
        for column in range(self.output_size):
            total = 0.0
            for row in range(batch_size):
                total += dz.data[row * self.output_size + column]
            bias_values.append(total)
        self.bias_gradients = Tensor(
            bias_values,
            shape=(self.output_size,),
        )
        # Gradiente que debe recibir la capa anterior.
        input_gradients = dz.matmul(self.weights.transpose())
        return input_gradients
    def apply_gradients(self, weight_optimizer, bias_optimizer):
        """
        Actualiza pesos y sesgos usando dos optimizadores independientes.
        Es importante que cada conjunto de parámetros tenga su propio
        optimizador, especialmente con Momentum y Adam.
        """
        if self.weight_gradients is None or self.bias_gradients is None:
            raise RuntimeError(
                "Debes ejecutar backward antes de actualizar los parámetros."
            )
        if weight_optimizer is bias_optimizer:
            raise ValueError(
                "Pesos y sesgos necesitan instancias de optimizador "
                "independientes."
            )
        if not callable(getattr(weight_optimizer, "update", None)):
            raise TypeError("weight_optimizer debe tener el método update.")
        if not callable(getattr(bias_optimizer, "update", None)):
            raise TypeError("bias_optimizer debe tener el método update.")
        new_weights = weight_optimizer.update(
            self.weights,
            self.weight_gradients,
        )
        new_bias = bias_optimizer.update(
            self.bias,
            self.bias_gradients,
        )
        _validate_tensor(new_weights, "resultado del optimizador de pesos")
        _validate_tensor(new_bias, "resultado del optimizador de sesgos")
        if new_weights.shape != self.weights.shape:
            raise ValueError("El optimizador cambió la forma de los pesos.")
        if new_bias.shape != self.bias.shape:
            raise ValueError("El optimizador cambió la forma de los sesgos.")
        self.weights = new_weights
        self.bias = new_bias
    def zero_grad(self):
        """Descarta los gradientes calculados anteriormente."""
        self.weight_gradients = None
        self.bias_gradients = None
    def parameters(self):
        """Devuelve los parámetros entrenables de la capa."""
        return self.weights, self.bias
    def __repr__(self):
        return (
            f"Dense(input_size={self.input_size}, "
            f"output_size={self.output_size}, "
            f"activation='{self.activation}')"
        )