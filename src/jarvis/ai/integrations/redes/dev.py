from dataclasses import dataclass, field
from enum import Enum
from jarvis.datatypes import DataTypeManager
import json
import random
import math
import ast
import operator
#===============================clases de datos=========================
class Activation(Enum):
    Relu = "relu"
    Sigmoid = "sigmoid"
    tanh = "tanh"
    gelu = "gelu"
    none = "none"
    Lambda = "lambda"
@dataclass
class neural():
    name: str
    activation: Activation | str
    layers: int
    enters: int
    results: int
    _lambda: str = ""
    layers_sizes: list[int|float] = field(default_factory=list)
    weigths: list[list[list[int|float]]] = field(default_factory=list)
    bias: list[list[int|float]] = field(default_factory=list)
    def __post_init__(self):
        if not isinstance(self.name, str) or isinstance(self.name, bool):
            raise ValueError("El nombre debe ser texto")
        if not isinstance(self.activation, (Activation, str)):
            raise ValueError("Activación no válida")
        if isinstance(self.activation, str) and self.activation != "lambda":
            raise ValueError("La activación es incorrecta")
        if not isinstance(self.layers, int) or isinstance(self.layers, bool):
            raise ValueError(f"La cantidad de capas no es correcta")
@dataclass
class example_fit():
    name: str
    enters: list[list[int|float]] = field(default_factory=list)
    results: list[list[int|float]] = field(default_factory=list)
    def __post_init__(self):
        if not isinstance(self.name, str):
            raise ValueError("El nombre debe ser texto")
        if not isinstance(self.enters, list):
            raise ValueError("Las entradas deben ser una lista")
        if not isinstance(self.results, list):
            raise ValueError("Los resultados deben ser una lista")
#===========================logica de ejecucion========================
class neural_integration():
    manager = None
    def __enter__(self):
        self.manager = DataTypeManager()
        try:
            self.manager.create_type(
                name="Redes_neuronales_simples",
                fields={
                    "name":"text",
                    "activation":"text",
                    "lambda":"text",
                    "layers":"integer",
                    "enters":"integer",
                    "results":"integer",
                    "layers_sizes":"json",
                    "weigths":"json",
                    "bias":"json"
                },
                integration="Redes",
                identifier="name")
            self.manager.create_type(
                name="Entrenamientos",
                integration="Redes",
                identifier="name",
                fields={
                "name":"text",
                "enters":"json",
                "results":"json"
                }
            )
        except Exception:
            pass
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        return None
    def create_training_list(self, name:str, enters: list, results: list):
        self.manager.create_object(
            type_name="Entrenamientos",
            data={
                "name":name,
                "enters": json.dumps(enters),
                "results":json.dumps(results)
            },integration="Redes"
        )
    def add_to_training_list(self, name:str, enters: list, results:list)->str:
        try:
            list = self._charge_list(name=name)
            list.enters.extend(enters)
            list.results.extend(results)
            changes = {
                "enters": list.enters,
                "results": list.results
            }
            self.manager.edit_object(type_name="Entrenamientos",identifier=name,changes=changes,integration="Redes")
            return "Pruebas agregadas correctamente"
        except Exception as e:
            raise ValueError(f"Error agregando a lista {name}: {e}")
    def delete_from_training_list(self, name:str, enters: list)->str:
        try:
            list = self._charge_list(name=name)
            indices = [i for i, e in enumerate(list.enters) if e in enters]
            list.enters[:] = [
                e for i, e in enumerate(list.enters)
                if i not in indices
            ]
            list.results[:] = [
                r for i, r in enumerate(list.results)
                if i not in indices
            ]
            changes = {
                "enters": list.enters,
                "results": list.results
            }
            self.manager.edit_object(type_name="Entrenamientos",identifier=name,changes=changes,integration="Redes")
            return "Pruebas eliminadas correctamente"
        except Exception as e:
            raise ValueError(f"Error eliminando de lista {name}: {e}")
    def create_network(self, name: str, activation: str | None, layers: int, enters:int, results:int,layers_sizes:list):
        lmb = ""
        if activation:
            if activation in Activation._value2member_map_:
                activationm = Activation(activation)
            else:
                if activation.startswith("lambda "):
                    activationm = "lambda"
                    lmb = activation.split(" ", 1)[1]
                    if not lmb:
                        raise ValueError("La expresión lambda está vacía.")
                else:
                    raise ValueError("Activación no válida")
        else:
            activationm = Activation("none")
        if not layers == len(layers_sizes):
            raise ValueError("El tamaño del array layers_size es invalido")
        _lys = [enters, *layers_sizes, results]
        weigths = [
            [
                [
                    round(random.uniform(-2.0, 2.0), 3)
                    for _ in range(_lys[i + 1])
                ]
                for _ in range(_lys[i])
            ]
            for i in range(layers + 1)
        ]
        bias = [
            [
                round(random.uniform(-2.0, 2.0), 4)
                for _ in range(_lys[i + 1])
            ]
            for i in range(layers + 1)
        ]
        self.manager.create_object(
                type_name="Redes_neuronales_simples",
                data={
                    "name":name,
                    "activation": (
                            activationm.value
                            if isinstance(activationm, Activation)
                            else activationm
                        ),
                    "lambda":lmb,
                    "layers":layers,
                    "enters":enters,
                    "results":results,
                    "layers_sizes":json.dumps(layers_sizes),
                    "weigths":json.dumps(weigths),
                    "bias":json.dumps(bias)
                },integration="Redes"
            )    
    def edit_network(
        self,
        name: str,
        activation: str | None = None,
        layers: int | None = None,
        enters: int | None = None,
        results: int | None = None,
        layers_sizes: list | None = None
    ):
        net = self._charge_network(name)
        if net is None:
            raise ValueError("No existe la red")
        changes = {}
        flag = False
        activation = activation if activation is not None else net.activation
        layers = layers if layers is not None else net.layers
        enters = enters if enters is not None else net.enters
        results = results if results is not None else net.results
        layers_sizes = layers_sizes if layers_sizes is not None else net.layers_sizes
        if activation != net.activation:
            if isinstance(activation, Activation):
                activation = activation.value
            if activation in Activation._value2member_map_:
                changes["activation"] = activation
                changes["lambda"] = ""
            elif isinstance(activation, str) and activation.startswith("lambda "):
                changes["activation"] = "lambda"
                changes["lambda"] = activation.split(" ", 1)[1]
            else:
                raise ValueError("Activación no válida")
        if layers != net.layers:
            changes["layers"] = layers
            flag = True
        if enters != net.enters:
            changes["enters"] = enters
            flag = True
        if results != net.results:
            changes["results"] = results
            flag = True
        if layers_sizes != net.layers_sizes:
            changes["layers_sizes"] = json.dumps(layers_sizes)
            flag = True
        if not isinstance(layers, int) or isinstance(layers, bool) or layers < 1:
            raise ValueError("Cantidad de capas no válida")
        if not isinstance(enters, int) or isinstance(enters, bool) or enters < 1:
            raise ValueError("Cantidad de entradas no válida")
        if not isinstance(results, int) or isinstance(results, bool) or results < 1:
            raise ValueError("Cantidad de resultados no válida")
        if layers != len(layers_sizes):
            raise ValueError("La cantidad de capas no coincide con layers_sizes")
        if any(not isinstance(size, int) or isinstance(size, bool) or size < 1 for size in layers_sizes):
            raise ValueError("Tamaño de capa no válido")
        if flag:
            _lys = [enters, *layers_sizes, results]
            bias = [
                [
                    round(random.uniform(-2.0, 2.0), 4)
                    for _ in range(_lys[i + 1])
                ]
                for i in range(layers + 1)
            ]
            weigths = [
                [
                    [
                        round(random.uniform(-2.0, 2.0), 3)
                        for _ in range(_lys[i + 1])
                    ]
                    for _ in range(_lys[i])
                ]
                for i in range(layers + 1)
            ]
            changes["bias"] = json.dumps(bias)
            changes["weigths"] = json.dumps(weigths)
        self.manager.edit_object(
            type_name="Redes_neuronales_simples",
            identifier=name,
            changes=changes,
            integration="Redes"
        )
    def _activation(self, activacion: str, value, lmb: str = ""):
        if activacion == "relu":
            return max(0.0, value)
        elif activacion == "sigmoid":
            if value >= 0:
                return 1.0 / (1.0 + math.exp(-value))
            exp_value = math.exp(value)
            return exp_value / (1.0 + exp_value)
        elif activacion == "tanh":
            return math.tanh(value)
        elif activacion == "gelu":
            if value > 10:
                return value
            if value < -10:
                return 0.0
            c = math.sqrt(2.0 / math.pi)
            return 0.5 * value * (
                1.0 + math.tanh(c * (value + 0.044715 * value**3))
            )
        elif activacion == "none":
            return value
        elif activacion == "lambda":
            if not lmb:
                raise ValueError("La expresión lambda está vacía")
            return self.texto_a_lambda(lmb)(value)
        raise ValueError("Activación no válida")
    def _charge_list(self, name: str) -> example_fit | None:
        try:
            data = self.manager.get_object(
                type_name="Entrenamientos",
                identifier=name,
                integration="Redes"
            )
            if not data:
                return None
            return example_fit(
                name=data["name"],
                enters=json.loads(data["enters"])
                    if isinstance(data["enters"], str)
                    else data["enters"],
                results=json.loads(data["results"])
                    if isinstance(data["results"], str)
                    else data["results"]
            )
        except Exception:
            return None
    def _charge_network(self, name: str) -> neural | None:
        try:
            data = self.manager.get_object(
                type_name="Redes_neuronales_simples",
                identifier=name,
                integration="Redes"
            )
            if not data:
                return None
            return neural(
                name=data["name"],
                activation=(
                    Activation(data["activation"])
                    if data["activation"] in Activation._value2member_map_
                    else data["activation"]
                ),
                layers=data["layers"],
                enters=data["enters"],
                results=data["results"],
                _lambda=data.get("lambda", ""),
                layers_sizes=json.loads(data["layers_sizes"])
                    if isinstance(data["layers_sizes"], str)
                    else data["layers_sizes"],
                weigths=json.loads(data["weigths"])
                    if isinstance(data["weigths"], str)
                    else data["weigths"],
                bias=json.loads(data["bias"])
                    if isinstance(data["bias"], str)
                    else data["bias"]
            )
        except Exception:
            return None
    def delete_training_list(self, name: str)-> str:
        try:
            self.manager.delete_object(type_name="Entrenamientos", identifier=name,integration="Redes")
        except Exception as e:
            return ValueError(f"Error eliminando la lista {name}: {e}")
    def delete_network(self, name: str)-> str:
            try:
                self.manager.delete_object(type_name="Redes_neuronales_simples", identifier=name,integration="Redes")
            except Exception as e:
                return ValueError(f"Error eliminando la red {name}: {e}")
    def execute_network(self, name:str, enters:list)->list:
        net = self._charge_network(name=name)
        if net:
            activation = (
                net.activation.value
                if isinstance(net.activation, Activation)
                else net.activation
            )
            if net.enters != len(enters):
                raise ValueError("El tamaño de la lista de entradas es incorrecto")
            net.layers += 1
            net.layers_sizes.append(net.results)
            this=enters
            for i in range(net.layers):
                next = []
                for j in range(net.layers_sizes[i]):
                    value = 0
                    for k in range(len(this)):
                        value += net.weigths[i][k][j]*this[k]
                    next.append(self._activation(
                            activation,
                            value + net.bias[i][j],
                            net._lambda
                        ))
                this = next
            return [round(resultado, 8) for resultado in this]
        else:
            return []
    def texto_a_lambda(self, texto: str):
        operaciones = {
            ast.Add, ast.Sub, ast.Mult, ast.Div,
            ast.Pow, ast.Mod, ast.FloorDiv,
            ast.UAdd, ast.USub,
        }
        funciones = {
            nombre: getattr(math, nombre)
            for nombre in (
                "sin", "cos", "tan", "sqrt",
                "exp", "log", "log10"
            )
        }
        funciones["abs"] = abs
        if texto.strip().startswith("lambda"):
            texto = texto.split(":", 1)[1].strip()
        arbol = ast.parse(texto, mode="eval")
        def validar(nodo):
            if isinstance(nodo, ast.Expression):
                validar(nodo.body)
            elif isinstance(nodo, ast.Constant):
                if not isinstance(nodo.value, (int, float)):
                    raise ValueError("Solo se permiten números.")
            elif isinstance(nodo, ast.Name):
                if nodo.id != "x" and nodo.id not in funciones:
                    raise ValueError(
                        f"Variable no permitida: {nodo.id}"
                    )
            elif isinstance(nodo, ast.BinOp):
                if type(nodo.op) not in operaciones:
                    raise ValueError("Operación no permitida.")
                validar(nodo.left)
                validar(nodo.right)
            elif isinstance(nodo, ast.UnaryOp):
                if type(nodo.op) not in operaciones:
                    raise ValueError("Operación no permitida.")
                validar(nodo.operand)
            elif isinstance(nodo, ast.Call):
                if not isinstance(nodo.func, ast.Name):
                    raise ValueError("Función no permitida.")
                if nodo.func.id not in funciones:
                    raise ValueError("Función no permitida.")
                if nodo.keywords:
                    raise ValueError("No se permiten argumentos nombrados.")
                for argumento in nodo.args:
                    validar(argumento)
            else:
                raise ValueError("Expresión no permitida.")
        validar(arbol)
        codigo = compile(arbol, "<texto_a_lambda>", "eval")
        return lambda x: eval(
            codigo,
            {"__builtins__": {}},
            {"x": x, **funciones}
        )
    def _vrfy_mtr(self, mtx, nm)-> bool:
            if not mtx:
                return False
            clm = nm
            for f in mtx:
                if len(f) != clm:
                    return False
            return True
    def _activation_derivative(
        self,
        activation: Activation | str,
        value: float,
        lmb: str = ""
    ) -> float:
        if activation == Activation.Relu or activation == "relu":
            return 1.0 if value > 0 else 0.0
        elif activation == Activation.Sigmoid or activation == "sigmoid":
            result = self._activation("sigmoid", value)
            return result * (1 - result)
        elif activation == Activation.tanh or activation == "tanh":
            result = math.tanh(value)
            return 1 - result**2
        elif activation == Activation.gelu or activation == "gelu":
            c = math.sqrt(2 / math.pi)
            u = c * (value + 0.044715 * value**3)
            t = math.tanh(u)
            return (
                0.5 * (1 + t)
                + 0.5 * value * (1 - t**2)
                * c * (1 + 3 * 0.044715 * value**2)
            )
        elif activation == Activation.none or activation == "none":
            return 1.0
        elif activation == "lambda":
            if not lmb:
                raise ValueError("La expresión lambda está vacía")
            return self._lambda_derivative(lmb, value)
        raise ValueError("Activación no válida")
    def _lambda_derivative(self, expression: str, value: float) -> float:
        f = self.texto_a_lambda(expression)
        h = 1e-5
        return (f(value + h) - f(value - h)) / (2 * h)
    def train_network(
        self,
        red: str,
        entrenamiento: str,
        constante: int | float = 0.5,
        epochs: int = 1000,
    ) -> str:
        try:
            net = self._charge_network(red)
            datos = self._charge_list(entrenamiento)
            if net is None:
                return f"No existe la red '{red}'."
            if datos is None:
                return f"No existe la lista '{entrenamiento}'."
            if (
                not isinstance(constante, (int, float))
                or isinstance(constante, bool)
                or constante <= 0
            ):
                return "La constante de aprendizaje debe ser mayor que cero."
            if not isinstance(epochs, int) or isinstance(epochs, bool) or epochs <= 0:
                return "La cantidad de épocas debe ser un entero mayor que cero."
            if not datos.enters or not datos.results:
                return "La lista de entrenamiento está vacía."
            if len(datos.enters) != len(datos.results):
                return "La cantidad de entradas y resultados no coincide."
            activation = (
                net.activation.value
                if isinstance(net.activation, Activation)
                else net.activation
            )
            for entradas, esperados in zip(datos.enters, datos.results):
                if len(entradas) != net.enters:
                    return "Un ejemplo tiene una cantidad incorrecta de entradas."
                if len(esperados) != net.results:
                    return "Un ejemplo tiene una cantidad incorrecta de resultados."
            if len(net.weigths) != len(net.bias):
                return "La estructura de pesos y sesgos no coincide."
            for layer_index, layer_weights in enumerate(net.weigths):
                if not layer_weights:
                    return "La estructura de pesos no es válida."
                cantidad_destinos = len(net.bias[layer_index])
                for weights in layer_weights:
                    if len(weights) != cantidad_destinos:
                        return "La estructura de pesos no es válida."
            for fila in datos.enters + datos.results:
                for valor in fila:
                    if not isinstance(valor, (int, float)) or isinstance(valor, bool):
                        return "Los datos de entrenamiento deben ser numéricos."
                    if not math.isfinite(valor):
                        return "Los datos contienen valores no válidos."
            for _ in range(epochs):
                grad_weights = [
                    [
                        [0.0 for _ in neuron_weights]
                        for neuron_weights in layer_weights
                    ]
                    for layer_weights in net.weigths
                ]
                grad_bias = [
                    [0.0 for _ in layer_bias]
                    for layer_bias in net.bias
                ]
                total_loss = 0.0
                for entradas, esperados in zip(datos.enters, datos.results):
                    activations = [list(entradas)]
                    zs = []
                    # ---------- Forward propagation ----------
                    for layer_index, layer_weights in enumerate(net.weigths):
                        z_layer = []
                        a_layer = []
                        for destino in range(len(net.bias[layer_index])):
                            z = net.bias[layer_index][destino]
                            for origen, valor in enumerate(activations[-1]):
                                z += layer_weights[origen][destino] * valor
                            z_layer.append(z)
                            a_layer.append(
                                self._activation(activation, z, net._lambda)
                            )
                        zs.append(z_layer)
                        activations.append(a_layer)
                    predicted = activations[-1]
                    # ---------- Error de salida ----------
                    output_delta = []
                    for predicted_value, expected_value, z in zip(
                        predicted, esperados, zs[-1]
                    ):
                        error = predicted_value - expected_value
                        total_loss += error ** 2
                        output_delta.append(
                            2 * error
                            * self._activation_derivative(
                                activation, z, net._lambda
                            )
                        )
                    deltas = [None] * len(net.weigths)
                    deltas[-1] = output_delta
                    # ---------- Backpropagation ----------
                    for layer_index in range(len(net.weigths) - 2, -1, -1):
                        layer_delta = []
                        for neuron_index, z in enumerate(zs[layer_index]):
                            downstream_error = 0.0
                            next_layer_weights = net.weigths[layer_index + 1]
                            for next_neuron, next_delta in enumerate(
                                deltas[layer_index + 1]
                            ):
                                downstream_error += (
                                    next_layer_weights[neuron_index][next_neuron]
                                    * next_delta
                                )
                            layer_delta.append(
                                downstream_error
                                * self._activation_derivative(
                                    activation, z, net._lambda
                                )
                            )
                        deltas[layer_index] = layer_delta
                    # ---------- Acumula gradientes ----------
                    for layer_index, layer_delta in enumerate(deltas):
                        previous_activations = activations[layer_index]
                        for destino, delta in enumerate(layer_delta):
                            grad_bias[layer_index][destino] += delta
                            for origen, previous_value in enumerate(
                                previous_activations
                            ):
                                grad_weights[layer_index][origen][destino] += (
                                    delta * previous_value
                                )
                # ---------- Actualiza pesos y sesgos ----------
                batch_size = len(datos.enters)
                def limitar_gradiente(valor, limite=1.0):
                    return max(-limite, min(limite, valor))
                for layer_index, layer_weights in enumerate(net.weigths):
                    for origen, weights in enumerate(layer_weights):
                        for destino in range(len(weights)):
                            gradient = limitar_gradiente(
                                grad_weights[layer_index][origen][destino] / batch_size
                            )
                            net.weigths[layer_index][origen][destino] -= constante * gradient
                            if not math.isfinite(net.weigths[layer_index][origen][destino]):
                                raise ValueError("Los pesos alcanzaron valores no válidos.")
                    for destino in range(len(net.bias[layer_index])):
                        gradient = limitar_gradiente(
                            grad_bias[layer_index][destino] / batch_size
                        )
                        net.bias[layer_index][destino] -= constante * gradient
                        net.bias[layer_index][destino] -= constante * gradient
                        if not math.isfinite(net.bias[layer_index][destino]):
                            raise ValueError("Los sesgos alcanzaron valores no válidos.")
            net.weigths = [
                [
                    [round(peso, 8) for peso in neuron_weights]
                    for neuron_weights in layer_weights
                ]
                for layer_weights in net.weigths
            ]
            net.bias = [
                [round(sesgo, 8) for sesgo in layer_bias]
                for layer_bias in net.bias
            ]
            self.manager.edit_object(
                type_name="Redes_neuronales_simples",
                identifier=red,
                changes={
                    "weigths": json.dumps(net.weigths),
                    "bias": json.dumps(net.bias),
                },
                integration="Redes",
            )
            average_loss = total_loss / (len(datos.enters) * net.results)
            return (
                f"Entrenamiento completado. Épocas: {epochs}. "
                f"Error final: {average_loss:.8f}"
            )
        except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
            return f"No se pudo entrenar la red: {error}"