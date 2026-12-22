import importlib
import platform
import jarvis.config as config
class DeviceManager:
    """Detecta y administra CPU y GPU mediante distintos backends."""
    _SUPPORTED_DEVICES = ("auto", "cpu", "cuda", "rocm", "xpu", "mps", "directml")
    def __init__(self, device=None, precision=None):
        if device is None:
            device = config.AI_DEVICE
        if precision is None:
            precision = config.AI_PRECISION
        if not isinstance(device, str):
            raise TypeError("device debe ser una cadena.")
        if not isinstance(precision, str):
            raise TypeError("precision debe ser una cadena.")
        device = device.strip().lower()
        precision = precision.strip().lower()
        if device not in self._SUPPORTED_DEVICES:
            raise ValueError("device no compatible.")
        if precision not in ("float32", "float64"):
            raise ValueError("precision debe ser 'float32' o 'float64'.")
        self.precision = precision
        self._numpy = self._load_module("numpy")
        self._cupy = self._load_module("cupy")
        self._torch = self._load_optional_module("torch")
        self._torch_directml = self._load_optional_module("torch_directml")
        self._torch_device = None
        self._directml_device = None
        self.device = "cpu"
        self.backend = "numpy"
        self.name = platform.processor() or platform.machine() or "CPU"
        self.rocm_available = self._check_rocm()
        self.cuda_available = self._check_cuda()
        self.xpu_available = self._check_xpu()
        self.mps_available = self._check_mps()
        self.directml_available = self._check_directml()
        self.gpu_available = any((self.cuda_available, self.rocm_available, self.xpu_available, self.mps_available, self.directml_available))
        if device == "cpu":
            return
        candidates = ("rocm", "cuda", "xpu", "mps", "directml") if device == "auto" else (device,)
        for candidate in candidates:
            if self._select_device(candidate):
                return
        if device != "auto":
            raise RuntimeError(f"No hay un dispositivo compatible disponible para '{device}'.")
    @staticmethod
    def _load_module(name):
        try:
            return importlib.import_module(name)
        except Exception:
            return None
    @classmethod
    def _load_optional_module(cls, name):
        try:
            return cls._load_module(name)
        except Exception:
            return None
    def _check_rocm(self):
        try:
            return self._torch is not None and bool(self._torch.version.hip) and self._torch.cuda.is_available()
        except Exception:
            return False
    def _check_cuda(self):
        if self._torch is not None and not self._check_rocm():
            try:
                if self._torch.cuda.is_available():
                    return True
            except Exception:
                pass
        if self._cupy is not None:
            try:
                return self._cupy.cuda.runtime.getDeviceCount() > 0
            except Exception:
                pass
        return False
    def _check_xpu(self):
        try:
            return self._torch is not None and self._torch.xpu.is_available()
        except Exception:
            return False
    def _check_mps(self):
        try:
            return self._torch is not None and self._torch.backends.mps.is_available() and self._torch.backends.mps.is_built()
        except Exception:
            return False
    def _check_directml(self):
        if platform.system() != "Windows" or self._torch_directml is None or self._torch is None:
            return False
        try:
            device_count = getattr(self._torch_directml, "device_count", None)
            if callable(device_count) and device_count() < 1:
                return False
            self._directml_device = self._torch_directml.device()
            first = self._torch.tensor([1.0]).to(self._directml_device)
            second = self._torch.tensor([2.0]).to(self._directml_device)
            result = (first + second).sum().item()
            if abs(float(result) - 3.0) > 1e-5:
                self._directml_device = None
                return False
            get_name = getattr(self._torch_directml, "device_name", None)
            if callable(get_name):
                try:
                    self.name = get_name(0) or "GPU compatible con DirectML"
                except Exception:
                    self.name = "GPU compatible con DirectML"
            return True
        except Exception:
            self._directml_device = None
            return False
    def _select_device(self, candidate):
        if candidate == "rocm" and self.rocm_available:
            self.device, self.backend = "rocm", "pytorch-rocm"
            self._torch_device = self._torch.device("cuda")
            self.name = self._torch.cuda.get_device_name(0)
            return True
        if candidate == "cuda" and self.cuda_available:
            if self._torch is not None and self._torch.cuda.is_available():
                self.device, self.backend = "cuda", "pytorch-cuda"
                self._torch_device = self._torch.device("cuda")
                self.name = self._torch.cuda.get_device_name(0)
            elif self._cupy is not None:
                self.device, self.backend = "cuda", "cupy"
                name = self._cupy.cuda.runtime.getDeviceProperties(self._cupy.cuda.Device().id)["name"]
                self.name = name.decode("utf-8", errors="replace") if isinstance(name, bytes) else name
            else:
                return False
            return True
        if candidate == "xpu" and self.xpu_available:
            self.device, self.backend = "xpu", "pytorch-xpu"
            self._torch_device = self._torch.device("xpu")
            self.name = self._torch.xpu.get_device_name(0)
            return True
        if candidate == "mps" and self.mps_available:
            self.device, self.backend = "mps", "pytorch-mps"
            self._torch_device = self._torch.device("mps")
            self.name = "Apple GPU (Metal)"
            return True
        if candidate == "directml" and self.directml_available:
            self.device, self.backend = "directml", "torch-directml"
            self._torch_device = self._directml_device
            if not self.name or self.name == platform.processor():
                self.name = "GPU compatible con DirectML"
            return True
        return False
    @property
    def xp(self):
        """Devuelve el backend numérico activo."""
        if self.backend == "cupy":
            return self._cupy
        if self.backend == "numpy":
            if self._numpy is None:
                raise RuntimeError("Se necesita instalar NumPy para utilizar CPU.")
            return self._numpy
        return self._torch
    @property
    def torch(self):
        return self._torch
    @property
    def torch_device(self):
        return self._torch_device
    @property
    def dtype(self):
        if self._torch_device is not None:
            return getattr(self._torch, self.precision)
        return getattr(self.xp, self.precision)
    def array(self, data, dtype=None):
        dtype = self.dtype if dtype is None else dtype
        if self._torch_device is not None:
            return self._torch.as_tensor(data, dtype=dtype, device=self._torch_device)
        return self.xp.asarray(data, dtype=dtype)
    def to_cpu(self, data):
        if self.backend == "cupy":
            return self._cupy.asnumpy(data)
        if self._torch_device is not None:
            return data.detach().cpu().numpy()
        if self._numpy is None:
            raise RuntimeError("Se necesita instalar NumPy para convertir datos.")
        return self._numpy.asarray(data)
    def to_list(self, data):
        if self.backend == "cupy":
            data = self._cupy.asnumpy(data)
        elif self._torch_device is not None:
            data = data.detach().cpu()
        return data.tolist() if hasattr(data, "tolist") else list(data)
    def synchronize(self):
        if self.backend == "cupy":
            self._cupy.cuda.Stream.null.synchronize()
        elif self.device in ("cuda", "rocm"):
            self._torch.cuda.synchronize()
        elif self.device == "xpu":
            self._torch.xpu.synchronize()
        elif self.device == "mps":
            self._torch.mps.synchronize()
    def get_device_info(self):
        return {
            "device": self.device,
            "backend": self.backend,
            "name": self.name,
            "gpu_available": self.gpu_available,
            "cuda_available": self.cuda_available,
            "rocm_available": self.rocm_available,
            "xpu_available": self.xpu_available,
            "mps_available": self.mps_available,
            "directml_available": self.directml_available,
            "precision": self.precision,
        }