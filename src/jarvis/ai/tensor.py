import math
import builtins
def _infer_shape(data):
    if not isinstance(data, (list, tuple)):
        return ()
    if not data:
        return (0,)
    child_shapes = [_infer_shape(item) for item in data]
    if any(shape != child_shapes[0] for shape in child_shapes):
        raise ValueError("Los datos deben tener una estructura rectangular.")
    return (len(data),) + child_shapes[0]
def _flatten(data):
    if not isinstance(data, (list, tuple)):
        if isinstance(data, bool) or not isinstance(data, (int, float)):
            raise TypeError("Los valores del tensor deben ser números.")
        if not math.isfinite(data):
            raise ValueError("Los valores del tensor deben ser finitos.")
        return [float(data)]
    result = []
    for item in data:
        result.extend(_flatten(item))
    return result
def _build_nested(data, shape):
    if not shape:
        return data[0]
    if shape[0] == 0:
        return []
    step = math.prod(shape[1:])
    if len(shape) == 1:
        return list(data)
    return [
        _build_nested(data[i * step:(i + 1) * step], shape[1:])
        for i in range(shape[0])
    ]
class Tensor:
    """Estructura numérica multidimensional basada en Python puro."""
    def __init__(self, data, shape=None):
        if shape is None:
            self.shape = _infer_shape(data)
        else:
            if not isinstance(shape, (list, tuple)):
                raise TypeError("shape debe ser una lista o tupla.")
            if any(not isinstance(dim, int) or isinstance(dim, bool) or dim < 0 for dim in shape):
                raise ValueError("Las dimensiones deben ser enteros no negativos.")
            self.shape = tuple(shape)
        self.data = _flatten(data)
        expected = math.prod(self.shape)
        if len(self.data) != expected:
            raise ValueError(
                f"La forma {self.shape} necesita {expected} valores, "
                f"pero recibió {len(self.data)}."
            )
    @property
    def ndim(self):
        """Devuelve la cantidad de dimensiones."""
        return len(self.shape)
    @property
    def size(self):
        """Devuelve la cantidad total de elementos."""
        return len(self.data)
    @classmethod
    def zeros(cls, shape):
        """Crea un tensor lleno de ceros."""
        shape = tuple(shape)
        return cls([0.0] * math.prod(shape), shape)
    @classmethod
    def ones(cls, shape):
        """Crea un tensor lleno de unos."""
        shape = tuple(shape)
        return cls([1.0] * math.prod(shape), shape)
    def to_list(self):
        """Convierte los datos internos a listas anidadas."""
        return _build_nested(self.data, self.shape)
    def reshape(self, shape):
        """Cambia la forma sin modificar los valores."""
        return Tensor(self.data, shape)
    def map(self, function):
        """Aplica una función a cada elemento."""
        if not callable(function):
            raise TypeError("function debe ser invocable.")
        return Tensor([function(value) for value in self.data], self.shape)
    def _apply(self, other, operation):
        """Aplica una operación entre dos tensores o un tensor y un número."""
        if isinstance(other, Tensor):
            if self.shape != other.shape:
                raise ValueError("Los tensores deben tener la misma forma.")
            values = [
                operation(a, b)
                for a, b in zip(self.data, other.data)
            ]
        elif isinstance(other, (int, float)) and not isinstance(other, bool):
            values = [operation(a, other) for a in self.data]
        else:
            raise TypeError("La operación requiere otro Tensor o un número.")
        return Tensor(values, self.shape)
    def __add__(self, other):
        return self._apply(other, lambda a, b: a + b)
    def __radd__(self, other):
        return self + other
    def __sub__(self, other):
        return self._apply(other, lambda a, b: a - b)
    def __rsub__(self, other):
        return self.map(lambda a: other - a)
    def __mul__(self, other):
        return self._apply(other, lambda a, b: a * b)
    def __rmul__(self, other):
        return self * other
    def __truediv__(self, other):
        return self._apply(other, lambda a, b: a / b)
    def __neg__(self):
        return self.map(lambda a: -a)
    def matmul(self, other):
        """Multiplica dos matrices bidimensionales."""
        if not isinstance(other, Tensor):
            raise TypeError("El segundo operando debe ser un Tensor.")
        if self.ndim != 2 or other.ndim != 2:
            raise ValueError("matmul requiere dos matrices bidimensionales.")
        rows, common = self.shape
        other_common, columns = other.shape
        if common != other_common:
            raise ValueError("Las dimensiones internas no coinciden.")
        result = []
        for row in range(rows):
            for column in range(columns):
                value = 0.0
                for k in range(common):
                    value += (
                        self.data[row * common + k]
                        * other.data[k * columns + column]
                    )
                result.append(value)
        return Tensor(result, (rows, columns))
    def transpose(self):
        """Intercambia filas y columnas de una matriz."""
        if self.ndim != 2:
            raise ValueError("transpose requiere una matriz bidimensional.")
        rows, columns = self.shape
        result = [
            self.data[row * columns + column]
            for column in range(columns)
            for row in range(rows)
        ]
        return Tensor(result, (columns, rows))
    def sum(self):
        """Suma todos los elementos."""
        return builtins.sum(self.data)
    def mean(self):
        """Calcula el promedio de todos los elementos."""
        if not self.data:
            raise ValueError("No se puede calcular el promedio de un tensor vacío.")
        return self.sum() / self.size
    def __len__(self):
        if self.ndim == 0:
            raise TypeError("Un tensor escalar no tiene longitud.")
        return self.shape[0]
    def __repr__(self):
        return f"Tensor(data={self.to_list()!r}, shape={self.shape})"