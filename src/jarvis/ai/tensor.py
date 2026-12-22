import math
import builtins
from jarvis.ai.device import DeviceManager
_DEVICE_MANAGER = None
def get_device_manager():
    """Obtiene el administrador de dispositivos compartido."""
    global _DEVICE_MANAGER
    if _DEVICE_MANAGER is None:
        _DEVICE_MANAGER = DeviceManager()
    return _DEVICE_MANAGER
def set_device_manager(manager):
    """Establece el administrador de dispositivos."""
    global _DEVICE_MANAGER
    if not isinstance(manager, DeviceManager):
        raise TypeError("manager debe ser una instancia de DeviceManager.")
    _DEVICE_MANAGER = manager
def _is_torch_backend(backend):
    return hasattr(backend, "Tensor") and hasattr(backend, "device")
def _get_backend():
    manager = get_device_manager()
    if manager.device == "cpu" and manager._numpy is None:
        return None
    return manager.xp
def _to_list(values):
    manager = get_device_manager()
    return manager.to_list(values)
def _as_array(data, shape=None):
    """Obtiene un arreglo plano en el dispositivo activo."""
    backend = _get_backend()
    if backend is None:
        values = _flatten(data)
        if shape is not None and len(values) != math.prod(shape):
            raise ValueError("La forma solicitada no coincide con el número de elementos.")
        return values
    manager = get_device_manager()
    try:
        if _is_torch_backend(backend):
            if isinstance(data, backend.Tensor):
                array = data.detach()
                if array.device != manager.torch_device or array.dtype != manager.dtype:
                    array = array.to(device=manager.torch_device, dtype=manager.dtype)
            else:
                array = backend.as_tensor(data, dtype=manager.dtype, device=manager.torch_device)
            if array.device.type == "cpu":
                if not bool(backend.isfinite(array).all()):
                    raise ValueError("Los valores del tensor deben ser finitos.")
        else:
            is_internal_array = isinstance(data, backend.ndarray)
            array = backend.asarray(data, dtype=manager.dtype)
            if array.dtype.kind not in ("i", "u", "f"):
                raise TypeError("Los valores del tensor deben ser números.")
            if not is_internal_array and not bool(backend.all(backend.isfinite(array))):
                raise ValueError("Los valores del tensor deben ser finitos.")
    except (TypeError, ValueError, RuntimeError) as exc:
        if isinstance(exc, ValueError) and "finitos" in str(exc):
            raise
        raise TypeError("Los valores del tensor deben ser números.") from exc
    if shape is not None:
        try:
            array = array.reshape(shape)
        except (ValueError, RuntimeError) as exc:
            raise ValueError("La forma solicitada no coincide con el número de elementos.") from exc
    return array.reshape(-1)
def _array_values(data):
    """Devuelve los valores como lista para conversiones explícitas."""
    backend = _get_backend()
    if backend is None:
        return list(data)
    if _is_torch_backend(backend):
        return data.detach().cpu().tolist()
    return _to_list(data)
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
    """Estructura numérica multidimensional con operaciones acelerables."""
    def __init__(self, data, shape=None):
        if shape is None:
            self.shape = _infer_shape(data)
        else:
            if not isinstance(shape, (list, tuple)):
                raise TypeError("shape debe ser una lista o tupla.")
            if any(not isinstance(dim, int) or isinstance(dim, bool) or dim < 0 for dim in shape):
                raise ValueError("Las dimensiones deben ser enteros no negativos.")
            self.shape = tuple(shape)
        self.data = _as_array(data, self.shape)
        expected = math.prod(self.shape)
        if self.size != expected:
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
        if _is_torch_backend(_get_backend()):
            return self.data.numel()
        return len(self.data)
    def copy(self):
        """Devuelve una copia independiente del Tensor."""
        backend = _get_backend()
        if backend is not None:
            if _is_torch_backend(backend):
                return self.data.clone()
            return self.data.copy()
        return list(self.data)
    @classmethod
    def zeros(cls, shape):
        """Crea un tensor lleno de ceros."""
        shape = tuple(shape)
        backend = _get_backend()
        if backend is not None:
            manager = get_device_manager()
            if _is_torch_backend(backend):
                data = backend.zeros(shape, dtype=manager.dtype, device=manager.torch_device)
            else:
                data = backend.zeros(shape, dtype=manager.dtype)
            return cls._from_array(data, shape)
        return cls([0.0] * math.prod(shape), shape)
    @classmethod
    def ones(cls, shape):
        """Crea un tensor lleno de unos."""
        shape = tuple(shape)
        backend = _get_backend()
        if backend is not None:
            manager = get_device_manager()
            if _is_torch_backend(backend):
                data = backend.ones(shape, dtype=manager.dtype, device=manager.torch_device)
            else:
                data = backend.ones(shape, dtype=manager.dtype)
            return cls._from_array(data, shape)
        return cls([1.0] * math.prod(shape), shape)
    @classmethod
    def _from_array(cls, data, shape):
        """Crea un Tensor desde un arreglo interno sin transferencias."""
        instance = cls.__new__(cls)
        instance.shape = tuple(shape)
        backend = _get_backend()
        if backend is None:
            instance.data = list(data)
        else:
            instance.data = data.reshape(-1)
        return instance
    def to_list(self):
        """Convierte los datos internos a listas anidadas."""
        return _build_nested(_array_values(self.data), self.shape)
    def reshape(self, shape):
        """Cambia la forma sin modificar los valores."""
        shape = tuple(shape)
        if math.prod(shape) != self.size:
            raise ValueError("La forma solicitada no coincide con el número de elementos.")
        backend = _get_backend()
        if backend is None:
            return Tensor(self.data, shape)
        return Tensor._from_array(self.data.reshape(shape), shape)
    def map(self, function):
        """Aplica una función a cada elemento."""
        if not callable(function):
            raise TypeError("function debe ser invocable.")
        values = [function(value) for value in _array_values(self.data)]
        return Tensor(values, self.shape)
    def _apply(self, other, operation):
        """Aplica una operación entre tensores o un tensor y un número."""
        if isinstance(other, Tensor):
            if self.shape != other.shape:
                raise ValueError("Los tensores deben tener la misma forma.")
            right = other.data
        elif isinstance(other, (int, float)) and not isinstance(other, bool):
            right = other
        else:
            raise TypeError("La operación requiere otro Tensor o un número.")
        backend = _get_backend()
        if backend is not None:
            result = operation(self.data, right)
            return Tensor._from_array(result, self.shape)
        if isinstance(other, Tensor):
            values = [operation(a, b) for a, b in zip(self.data, right)]
        else:
            values = [operation(a, right) for a in self.data]
        return Tensor(values, self.shape)
    def __add__(self, other):
        return self._apply(other, lambda a, b: a + b)
    def __radd__(self, other):
        return self + other
    def __sub__(self, other):
        return self._apply(other, lambda a, b: a - b)
    def __rsub__(self, other):
        if not isinstance(other, (int, float)) or isinstance(other, bool):
            return NotImplemented
        return self._apply(other, lambda a, b: b - a)
    def __neg__(self):
        return self._apply(-1, lambda a, b: a * b)
    def __mul__(self, other):
        return self._apply(other, lambda a, b: a * b)
    def __rmul__(self, other):
        return self * other
    def __truediv__(self, other):
        return self._apply(other, lambda a, b: a / b)
    def matmul(self, other):
        """Multiplica dos matrices 2D."""
        if not isinstance(other, Tensor):
            other = Tensor(other)
        if self.ndim != 2 or other.ndim != 2:
            raise ValueError("matmul requiere dos tensores 2D.")
        rows, inner = self.shape
        other_rows, columns = other.shape
        if inner != other_rows:
            raise ValueError("Las dimensiones de las matrices no son compatibles.")
        backend = _get_backend()
        if backend is not None:
            left = self.data.reshape(self.shape)
            right = other.data.reshape(other.shape)
            return Tensor._from_array(backend.matmul(left, right), (rows, columns))
        result = []
        for row in range(rows):
            for column in range(columns):
                value = sum(self.data[row * inner + index] * other.data[index * columns + column] for index in range(inner))
                result.append(value)
        return Tensor(result, (rows, columns))
    def transpose(self):
        """Intercambia filas y columnas de una matriz."""
        if self.ndim != 2:
            raise ValueError("transpose requiere una matriz bidimensional.")
        rows, columns = self.shape
        backend = _get_backend()
        if backend is not None:
            if _is_torch_backend(backend):
                result = self.data.reshape(self.shape).transpose(0, 1)
            else:
                result = backend.transpose(self.data.reshape(self.shape))
            return Tensor._from_array(result, (columns, rows))
        result = [self.data[row * columns + column] for column in range(columns) for row in range(rows)]
        return Tensor(result, (columns, rows))
    def sum(self):
        """Suma todos los elementos."""
        backend = _get_backend()
        if backend is not None:
            return backend.sum(self.data).item()
        return builtins.sum(self.data)
    def mean(self):
        """Calcula el promedio de todos los elementos."""
        if self.size == 0:
            raise ValueError("No se puede calcular el promedio de un tensor vacío.")
        return self.sum() / self.size
    def __len__(self):
        if self.ndim == 0:
            raise TypeError("Un tensor escalar no tiene longitud.")
        return self.shape[0]
    def __repr__(self):
        return f"Tensor(data={self.to_list()!r}, shape={self.shape})"