import os
import platform
from pathlib import Path
SYSTEM = platform.system()
def get_data_directory() -> Path:
    """Obtiene el directorio de datos según el sistema operativo."""
    if SYSTEM == "Windows":
        base_directory = os.getenv("LOCALAPPDATA")
        if base_directory:
            return Path(base_directory) / "JARVIS"
        return Path.home() / "AppData" / "Local" / "JARVIS"
    if SYSTEM == "Darwin":
        return Path.home() / "Library" / "Application Support" / "JARVIS"
    xdg_directory = os.getenv("XDG_DATA_HOME")
    if xdg_directory:
        return Path(xdg_directory) / "jarvis"
    return Path.home() / ".local" / "share" / "jarvis"
# Directorio de datos personalizable
DATA_DIR = Path(
    os.getenv("JARVIS_DATA_DIR", str(get_data_directory()))
).expanduser()
# Base de datos
DATABASE_PATH = DATA_DIR / "jarvis.db"
# Versión
VERSION = "0.3.8"
# Idioma configurable
DEFAULT_LANGUAGE = os.getenv("JARVIS_LANGUAGE", "es").strip() or "es"
# Configuración de hardware
AI_DEVICE = os.getenv("JARVIS_AI_DEVICE", "auto").strip().lower() or "auto"
AI_DEVICE_OPTIONS = (
    "auto",
    "cpu",
    "cuda",
    "rocm",
    "xpu",
    "mps",
    "directml",
)
if AI_DEVICE not in AI_DEVICE_OPTIONS:
    raise ValueError(
        f"JARVIS_AI_DEVICE debe ser uno de: {', '.join(AI_DEVICE_OPTIONS)}."
    )
# Precisión numérica del entrenamiento
AI_PRECISION = os.getenv("JARVIS_AI_PRECISION", "float32").strip().lower() or "float32"
AI_PRECISION_OPTIONS = ("float32", "float64")
if AI_PRECISION not in AI_PRECISION_OPTIONS:
    raise ValueError(
        f"JARVIS_AI_PRECISION debe ser uno de: {', '.join(AI_PRECISION_OPTIONS)}."
    )