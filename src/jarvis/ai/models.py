import random
from jarvis.ai.tensor import Tensor
from jarvis.ai.layers import Dense
from jarvis.ai.losses import (
    mean_squared_error,
    mean_squared_error_gradient,
    cross_entropy,
    cross_entropy_gradient,
)
from jarvis.ai.optimizers import SGD, Momentum, Adam
def _validate_positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} debe ser un entero.")
    if value <= 0:
        raise ValueError(f"{name} debe ser mayor que cero.")
def _validate_tensor(value, name):
    if not isinstance(value, Tensor):
        raise TypeError(f"{name} debe ser un Tensor.")
def _create_optimizer(name, learning_rate, momentum):
    """Crea una instancia nueva de optimizador."""
    if name == "sgd":
        return SGD(learning_rate=learning_rate)
    if name == "momentum":
        return Momentum(
            learning_rate=learning_rate,
            momentum=momentum,
        )
    if name == "adam":
        return Adam(learning_rate=learning_rate)
    raise ValueError(
        "Optimizador no soportado. Usa 'sgd', 'momentum' o 'adam'."
    )
def _select_rows(tensor, indices):
    """Construye un Tensor con las filas indicadas."""
    _validate_tensor(tensor, "tensor")
    if len(tensor.shape) != 2:
        raise ValueError("El Tensor debe ser una matriz 2D.")
    rows, columns = tensor.shape
    values = []
    for index in indices:
        if isinstance(index, bool) or not isinstance(index, int):
            raise TypeError("Los índices deben ser enteros.")
        if index < 0 or index >= rows:
            raise IndexError("Índice de fila fuera de rango.")
        start = index * columns
        end = start + columns
        values.extend(tensor.data[start:end])
    return Tensor(values, shape=(len(indices), columns))
class Sequential:
    """
    Modelo neuronal secuencial compuesto por capas Dense.
    Las capas se ejecutan en el orden en que se agregan.
    """
    def __init__(self, layers=None):
        self.layers = []
        self.loss_name = None
        self.optimizer_name = None
        self.learning_rate = None
        self.momentum = None
        self._weight_optimizers = []
        self._bias_optimizers = []
        if layers is not None:
            if not isinstance(layers, (list, tuple)):
                raise TypeError("layers debe ser una lista o una tupla.")
            for layer in layers:
                self.add(layer)
    def add(self, layer):
        """Agrega una capa Dense y comprueba que sus dimensiones coincidan."""
        if not isinstance(layer, Dense):
            raise TypeError("Solo se pueden agregar capas Dense.")
        if self.layers:
            previous = self.layers[-1]
            if previous.output_size != layer.input_size:
                raise ValueError(
                    "Las dimensiones de las capas no coinciden: "
                    f"la capa anterior produce {previous.output_size} "
                    f"valores, pero la nueva espera {layer.input_size}."
                )
        self.layers.append(layer)
        # Si el modelo ya estaba compilado, creamos optimizadores
        # independientes para los nuevos parámetros.
        if self.optimizer_name is not None:
            self._create_layer_optimizers(layer)
    def compile(
        self,
        loss="mse",
        optimizer="adam",
        learning_rate=0.001,
        momentum=0.9,
    ):
        """
        Configura la función de pérdida y el optimizador.
        loss:
            mse o cross_entropy
        optimizer:
            sgd, momentum o adam
        """
        if not self.layers:
            raise RuntimeError("Agrega al menos una capa antes de compilar.")
        if loss not in ("mse", "cross_entropy"):
            raise ValueError(
                "loss debe ser 'mse' o 'cross_entropy'."
            )
        if optimizer not in ("sgd", "momentum", "adam"):
            raise ValueError(
                "optimizer debe ser 'sgd', 'momentum' o 'adam'."
            )
        if (
            isinstance(learning_rate, bool)
            or not isinstance(learning_rate, (int, float))
            or learning_rate <= 0
        ):
            raise ValueError("learning_rate debe ser positivo.")
        if (
            isinstance(momentum, bool)
            or not isinstance(momentum, (int, float))
            or not 0 <= momentum < 1
        ):
            raise ValueError("momentum debe estar entre 0 y 1.")
        if loss == "cross_entropy" and self.layers[-1].activation != "none":
            raise ValueError(
                "La última capa debe usar activation='none' "
                "para cross_entropy, porque la pérdida recibe logits."
            )
        self.loss_name = loss
        self.optimizer_name = optimizer
        self.learning_rate = float(learning_rate)
        self.momentum = float(momentum)
        self._weight_optimizers = []
        self._bias_optimizers = []
        for layer in self.layers:
            self._create_layer_optimizers(layer)
    def _create_layer_optimizers(self, layer):
        """Asigna optimizadores independientes a pesos y sesgos."""
        weight_optimizer = _create_optimizer(
            self.optimizer_name,
            self.learning_rate,
            self.momentum,
        )
        bias_optimizer = _create_optimizer(
            self.optimizer_name,
            self.learning_rate,
            self.momentum,
        )
        self._weight_optimizers.append(weight_optimizer)
        self._bias_optimizers.append(bias_optimizer)
    def forward(self, inputs):
        """Propaga los datos a través de todas las capas."""
        if not self.layers:
            raise RuntimeError("El modelo no contiene capas.")
        _validate_tensor(inputs, "inputs")
        output = inputs
        for layer in self.layers:
            output = layer.forward(output)
        return output
    def predict(self, inputs):
        """Obtiene predicciones sin modificar los parámetros."""
        return self.forward(inputs)
    def _calculate_loss(self, predictions, targets):
        """Calcula la pérdida y su gradiente."""
        if self.loss_name == "mse":
            _validate_tensor(targets, "targets")
            loss_value = mean_squared_error(predictions, targets)
            gradients = mean_squared_error_gradient(
                predictions,
                targets,
            )
            return loss_value, gradients
        if self.loss_name == "cross_entropy":
            loss_value = cross_entropy(predictions, targets)
            gradients = cross_entropy_gradient(predictions, targets)
            return loss_value, gradients
        raise RuntimeError("Debes compilar el modelo antes de entrenarlo.")
    def train_step(self, inputs, targets):
        """
        Ejecuta un paso de entrenamiento:
        1. Propagación hacia adelante.
        2. Cálculo de pérdida.
        3. Retropropagación.
        4. Actualización de pesos y sesgos.
        """
        if self.loss_name is None:
            raise RuntimeError("Debes compilar el modelo primero.")
        predictions = self.forward(inputs)
        loss_value, gradients = self._calculate_loss(
            predictions,
            targets,
        )
        # Calculamos todos los gradientes antes de cambiar los pesos.
        for layer in reversed(self.layers):
            gradients = layer.backward(gradients)
        # Actualizamos cada capa con sus propios optimizadores.
        for index, layer in enumerate(self.layers):
            layer.apply_gradients(
                self._weight_optimizers[index],
                self._bias_optimizers[index],
            )
        return float(loss_value)
    def fit(
        self,
        inputs,
        targets,
        epochs=100,
        batch_size=None,
        shuffle=True,
        seed=None,
    ):
        """
        Entrena el modelo durante varias épocas.
        Devuelve una lista con la pérdida promedio de cada época.
        """
        if self.loss_name is None:
            raise RuntimeError("Debes compilar el modelo primero.")
        _validate_tensor(inputs, "inputs")
        if len(inputs.shape) != 2:
            raise ValueError("inputs debe ser una matriz 2D.")
        sample_count = inputs.shape[0]
        if sample_count <= 0:
            raise ValueError("El conjunto de datos está vacío.")
        _validate_positive_integer(epochs, "epochs")
        if batch_size is None:
            batch_size = sample_count
        _validate_positive_integer(batch_size, "batch_size")
        if not isinstance(shuffle, bool):
            raise TypeError("shuffle debe ser booleano.")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int)
        ):
            raise TypeError("seed debe ser un entero o None.")
        if self.loss_name == "mse":
            _validate_tensor(targets, "targets")
            if len(targets.shape) != 2:
                raise ValueError("targets debe ser una matriz 2D.")
            if targets.shape[0] != sample_count:
                raise ValueError(
                    "inputs y targets deben tener el mismo número de muestras."
                )
            if targets.shape[1] != self.layers[-1].output_size:
                raise ValueError(
                    "El tamaño de targets no coincide con la salida del modelo."
                )
        else:
            if not isinstance(targets, (list, tuple)):
                raise TypeError(
                    "Para cross_entropy, targets debe ser una lista o tupla."
                )
            if len(targets) != sample_count:
                raise ValueError(
                    "inputs y targets deben tener el mismo número de muestras."
                )
        generator = random.Random(seed)
        history = []
        for _ in range(epochs):
            indices = list(range(sample_count))
            if shuffle:
                generator.shuffle(indices)
            epoch_loss = 0.0
            for start in range(0, sample_count, batch_size):
                batch_indices = indices[start:start + batch_size]
                batch_inputs = _select_rows(inputs, batch_indices)
                if self.loss_name == "mse":
                    batch_targets = _select_rows(
                        targets,
                        batch_indices,
                    )
                else:
                    batch_targets = [
                        targets[index] for index in batch_indices
                    ]
                batch_loss = self.train_step(
                    batch_inputs,
                    batch_targets,
                )
                epoch_loss += batch_loss * len(batch_indices)
            history.append(epoch_loss / sample_count)
        return history
    def evaluate(self, inputs, targets):
        """Calcula la pérdida sin actualizar los parámetros."""
        if self.loss_name is None:
            raise RuntimeError("Debes compilar el modelo primero.")
        predictions = self.forward(inputs)
        loss_value, _ = self._calculate_loss(predictions, targets)
        return float(loss_value)
    def state_dict(self):
        """
        Devuelve los parámetros en estructuras serializables.
        Este resultado puede guardarse posteriormente mediante
        DataTypeManager.
        """
        return {
            "format_version": 1,
            "layers": [
                {
                    "input_size": layer.input_size,
                    "output_size": layer.output_size,
                    "activation": layer.activation,
                    "weights": layer.weights.to_list(),
                    "bias": layer.bias.to_list(),
                }
                for layer in self.layers
            ],
        }
    def load_state_dict(self, state):
        """Carga pesos y sesgos previamente guardados."""
        if not isinstance(state, dict):
            raise TypeError("state debe ser un diccionario.")
        if state.get("format_version") != 1:
            raise ValueError("Versión de estado no compatible.")
        saved_layers = state.get("layers")
        if not isinstance(saved_layers, list):
            raise ValueError("El estado no contiene una lista de capas.")
        if len(saved_layers) != len(self.layers):
            raise ValueError(
                "El estado contiene una cantidad diferente de capas."
            )
        new_parameters = []
        # Validamos todo antes de modificar el modelo.
        for layer, saved in zip(self.layers, saved_layers):
            if not isinstance(saved, dict):
                raise ValueError("Una capa guardada no es válida.")
            if saved.get("input_size") != layer.input_size:
                raise ValueError("input_size no coincide.")
            if saved.get("output_size") != layer.output_size:
                raise ValueError("output_size no coincide.")
            if saved.get("activation") != layer.activation:
                raise ValueError("La activación no coincide.")
            weights = Tensor(
                saved.get("weights"),
                shape=(layer.input_size, layer.output_size),
            )
            bias = Tensor(
                saved.get("bias"),
                shape=(layer.output_size,),
            )
            new_parameters.append((weights, bias))
        for layer, (weights, bias) in zip(
            self.layers,
            new_parameters,
        ):
            layer.weights = weights
            layer.bias = bias
            layer.zero_grad()
        # Los optimizadores deben reiniciar sus estados al cargar
        # parámetros sin un estado de entrenamiento asociado.
        if self.optimizer_name is not None:
            self.compile(
                loss=self.loss_name,
                optimizer=self.optimizer_name,
                learning_rate=self.learning_rate,
                momentum=self.momentum,
            )
    def __repr__(self):
        return (
            f"Sequential(layers={len(self.layers)}, "
            f"loss={self.loss_name!r}, "
            f"optimizer={self.optimizer_name!r})"
        )