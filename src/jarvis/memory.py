import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from .config import DATABASE_PATH
from .datatypes import DataTypeManager
# Base de datos utilizada por versiones anteriores.
LEGACY_DATABASE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "jarvis.db"
)
class MemoryStore:
    """Gestiona la memoria persistente de JARVIS por cuenta."""
    TYPE_NAME = "Memory"
    def __init__(
        self,
        db_path: str | Path | None = None,
        account_id: int | None = None,
    ):
        self.db_path = Path(db_path or DATABASE_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._types = DataTypeManager(
            db_path=self.db_path,
            account_id=account_id,
        )
        try:
            self._ensure_memory_type()
            # Los datos antiguos no tienen cuenta asociada.
            # Por eso se importan solo al usar la cuenta predeterminada.            
            if account_id is None:
                self._migrate_legacy_data()
        except Exception:
            self.close()
            raise
    def _ensure_memory_type(self) -> None:
        """Crea el tipo dinámico si todavía no existe."""
        if self._types.get_type(self.TYPE_NAME) is None:
            self._types.create_type(
                self.TYPE_NAME,
                {
                    "key": "text",
                    "value": "text",
                    "created_at": "datetime",
                    "updated_at": "datetime",
                },
                identifier="key",
            )
    def _migrate_legacy_data(self) -> None:
        """Importa recuerdos de las tablas antiguas sin duplicarlos."""
        now = datetime.now(timezone.utc).isoformat()
        sources = (
            (self.db_path, "memories"),
            (self.db_path, "memory"),
            (Path(LEGACY_DATABASE_PATH), "memory"),
        )
        for source_path, table_name in sources:
            if not source_path.is_file():
                continue
            with closing(sqlite3.connect(source_path)) as connection: 
                with connection:
                    connection.row_factory = sqlite3.Row
                    table = connection.execute(
                        """
                        SELECT name
                        FROM sqlite_master
                        WHERE type = 'table' AND name = ?
                        """,
                        (table_name,),
                    ).fetchone()
                    if table is None:
                        continue
                    columns = {
                        row["name"]
                        for row in connection.execute(
                            f"PRAGMA table_info({table_name})"
                        ).fetchall()
                    }
                    if not {"key", "value"}.issubset(columns):
                        continue
                    selected = ["key", "value"]
                    if "created_at" in columns:
                        selected.append("created_at")
                    if "updated_at" in columns:
                        selected.append("updated_at")
                    rows = connection.execute(
                        f"SELECT {', '.join(selected)} FROM {table_name}"
                    ).fetchall()
            for row in rows:
                key = row["key"]
                value = row["value"]
                if not isinstance(key, str) or not key.strip():
                    continue
                if not isinstance(value, str) or not value.strip():
                    continue
                # No sobrescribe un recuerdo que ya exista en esta cuenta.
                if self._types.get_object(self.TYPE_NAME, key) is not None:
                    continue
                self._types.create_object(
                    self.TYPE_NAME,
                    {
                        "key": key,
                        "value": value,
                        "created_at": (
                            row["created_at"]
                            if "created_at" in row.keys() and row["created_at"]
                            else now
                        ),
                        "updated_at": (
                            row["updated_at"]
                            if "updated_at" in row.keys() and row["updated_at"]
                            else now
                        ),
                    },
                )
    def _ensure_open(self) -> DataTypeManager:
        """Comprueba que el administrador siga disponible."""
        if self._types is None:
            raise RuntimeError("La conexión de memoria está cerrada.")
        return self._types
    def remember(self, key: str, value: str) -> None:
        """Guarda un recuerdo o actualiza uno existente."""
        self._validate(key, value)
        types = self._ensure_open()
        key = key.strip()
        value = value.strip()
        now = datetime.now(timezone.utc).isoformat()
        existing = types.get_object(self.TYPE_NAME, key)
        if existing is None:
            types.create_object(
                self.TYPE_NAME,
                {
                    "key": key,
                    "value": value,
                    "created_at": now,
                    "updated_at": now,
                },
            )
        else:
            types.edit_object(
                self.TYPE_NAME,
                key,
                {
                    "value": value,
                    "updated_at": now,
                },
            )
    def recall(self, key: str) -> str | None:
        """Recupera un recuerdo mediante su clave."""
        self._validate(key)
        row = self._ensure_open().get_object(
            self.TYPE_NAME,
            key.strip(),
        )
        return row["value"] if row else None
    def forget(self, key: str) -> bool:
        """Elimina un recuerdo mediante su clave."""
        self._validate(key)
        return self._ensure_open().delete_object(
            self.TYPE_NAME,
            key.strip(),
        )
    def search(self, query: str) -> list[dict]:
        """Busca recuerdos por coincidencia de texto."""
        self._validate(query)
        query = query.strip().casefold()
        rows = self._ensure_open().get_objects(self.TYPE_NAME)
        matches = [
            row
            for row in rows
            if query in row["key"].casefold()
            or query in row["value"].casefold()
        ]
        return sorted(
            matches,
            key=lambda row: row["updated_at"],
            reverse=True,
        )
    def get_all(self) -> list[dict]:
        """Devuelve todos los recuerdos de la cuenta activa."""
        rows = self._ensure_open().get_objects(self.TYPE_NAME)
        return sorted(
            rows,
            key=lambda row: row["updated_at"],
            reverse=True,
        )
    def clear(self) -> None:
        """Elimina todos los recuerdos de la cuenta activa."""
        types = self._ensure_open()
        for row in types.get_objects(self.TYPE_NAME):
            types.delete_object(self.TYPE_NAME, row["key"])
    @staticmethod
    def _validate(*values: str) -> None:
        """Valida los datos de entrada."""
        for value in values:
            if not isinstance(value, str):
                raise TypeError("Los datos deben ser cadenas de texto.")
            if not value.strip():
                raise ValueError("Los datos no pueden estar vacíos.")
    def close(self) -> None:
        """Cierra el administrador de tipos."""
        if self._types is not None:
            self._types.close()
            self._types = None
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
# Compatibilidad temporal con el código anterior.
# Cada operación abre y cierra su propio administrador.
def initialize_memory() -> None:
    with MemoryStore(DATABASE_PATH):
        pass
def save_memory(key: str, value: str) -> None:
    with MemoryStore(DATABASE_PATH) as store:
        store.remember(key, value)
def get_memory(key: str) -> str | None:
    with MemoryStore(DATABASE_PATH) as store:
        return store.recall(key)
def delete_memory(key: str) -> bool:
    with MemoryStore(DATABASE_PATH) as store:
        return store.forget(key)