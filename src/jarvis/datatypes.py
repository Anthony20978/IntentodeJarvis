import json
import re
import sqlite3
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from .config import DATABASE_PATH
class DataTypeManager:
    """Gestiona tipos de datos dinámicos mediante tablas SQLite."""
    ACCOUNT = ""
    FIELD_TYPES = {
        "text": "TEXT",
        "integer": "INTEGER",
        "real": "REAL",
        "boolean": "INTEGER",
        "date": "TEXT",
        "datetime": "TEXT",
        "json": "TEXT",
    }
    def __init__(
        self,
        db_path: str | Path | None = None,
        account_id: int | None = None,
    ):
        self.db_path = Path(db_path or DATABASE_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.db_path)
        self._connection.row_factory = sqlite3.Row
        try:
            self._initialize_database()
            if account_id is None:
                account_id = self._get_default_account_id()
            elif not self._account_exists(account_id):
                raise ValueError(
                    f"La cuenta '{account_id}' no existe."
                )
            self.account_id = account_id
        except Exception:
            self.close()
            raise
    def _migrate_types_table(self) -> None:
        """Migra la tabla anterior sin perder los tipos existentes."""
        columns = self._connection.execute(
            "PRAGMA table_info(_jarvis_types)"
        ).fetchall()
        column_names = {column["name"] for column in columns}
        if "account_id" in column_names:
            return
        self._connection.execute("""
            ALTER TABLE _jarvis_types
            RENAME TO _jarvis_types_legacy
        """)
        self._create_types_table()
        default_account_id = self._get_default_account_id()
        self._connection.execute("""
            INSERT INTO _jarvis_types (
                account_id,
                type_name,
                table_name,
                schema_json,
                identifier,
                created_at
            )
            SELECT ?, type_name, table_name, schema_json,
                identifier, created_at
            FROM _jarvis_types_legacy
        """, (default_account_id,))
        self._connection.execute(
            "DROP TABLE _jarvis_types_legacy"
        )
    def _get_default_account_id(self) -> int:
        row = self._connection.execute(
            "SELECT id FROM accounts WHERE is_default = 1"
        ).fetchone()
        if row is None:
            raise RuntimeError("No existe una cuenta predeterminada.")
        return row["id"]
    def _account_exists(self, account_id: int) -> bool:
        row = self._connection.execute(
            "SELECT 1 FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()
        return row is not None
    def create_account(self, name: str) -> int:
        """Crea una cuenta y devuelve su ID."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("El nombre de la cuenta no puede estar vacío.")
        with self._ensure_open() as connection:
            cursor = connection.execute(
                """
                INSERT INTO accounts (name, created_at,is_default)
                VALUES (?, ?,0)
                """,
                (
                    name.strip(),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
        return cursor.lastrowid
    def _create_types_table(self) -> None:
        """Crea la tabla de tipos con aislamiento por cuenta."""
        self._connection.execute("""
            CREATE TABLE _jarvis_types (
                account_id INTEGER NOT NULL,
                type_name TEXT NOT NULL,
                table_name TEXT NOT NULL UNIQUE,
                schema_json TEXT NOT NULL,
                identifier TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (account_id, type_name),
                FOREIGN KEY (account_id) REFERENCES accounts(id)
            )
        """)
    def _initialize_database(self) -> None:
        """Inicializa cuentas y definiciones de tipos."""
        with self._connection:
            self._connection.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    is_default INTEGER NOT NULL DEFAULT 0
                        CHECK (is_default IN (0,1)),
                    created_at TEXT NOT NULL
                )
            """)
            self._connection.execute("""
                INSERT OR IGNORE INTO accounts (name, created_at, is_default)
                VALUES (?, ?, 1)
            """, (
                "default",
                datetime.now(timezone.utc).isoformat(),
            ))
            self._connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_accounts_single_default
                ON accounts(is_default)
                WHERE is_default = 1
            """)
            columns = self._connection.execute(
                "PRAGMA table_info(_jarvis_types)"
            ).fetchall()
            if not columns:
                self._create_types_table()
            else:
                self._migrate_types_table()
    def _ensure_open(self) -> sqlite3.Connection:
        """Comprueba que la conexión siga abierta."""
        if self._connection is None:
            raise RuntimeError(
                "La conexión de tipos dinámicos está cerrada."
            )
        return self._connection
    @staticmethod
    def _validate_identifier(value: str) -> None:
        """Valida nombres de tipos y campos."""
        if not isinstance(value, str):
            raise TypeError("El nombre debe ser una cadena de texto.")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
            raise ValueError("El nombre contiene caracteres no permitidos.")
    def get_account_id_by_name(self, name: str) -> int | None:
        """Devuelve el ID de una cuenta mediante su nombre."""
        if not isinstance(name, str):
            raise TypeError("El nombre debe ser una cadena de texto.")
        if not name.strip():
            raise ValueError("El nombre de la cuenta no puede estar vacío.")
        row = self._ensure_open().execute(
            """
            SELECT id
            FROM accounts
            WHERE name = ?
            """,
            (name.strip(),),
        ).fetchone()
        return row["id"] if row else None
    def list_accounts(self) -> list[dict]:
        """Devuelve todas las cuentas registradas."""
        rows = self._ensure_open().execute(
            """
            SELECT id, name, is_default, created_at
            FROM accounts
            ORDER BY id
            """
        ).fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "is_default": bool(row["is_default"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    def create_type(
        self,
        name: str,
        fields: Mapping[str, str],
        identifier: str | None = None,
    ) -> dict:
        """
        Crea un tipo dinámico y su correspondiente tabla SQLite.
        Ejemplo:
            create_type(
                "User",
                {
                    "username": "text",
                    "age": "integer",
                },
            )
        """
        self._validate_identifier(name)
        if not isinstance(fields, Mapping):
            raise TypeError("Los campos deben proporcionarse como un diccionario.")
        if not fields:
            raise ValueError("El tipo debe tener al menos un campo.")
        validated_fields = {}
        for field_name, field_type in fields.items():
            self._validate_identifier(field_name)
            if field_name.lower() == "id":
                raise ValueError("'id' es un campo reservado.")
            if not isinstance(field_type, str):
                raise TypeError("El tipo de cada campo debe ser una cadena.")
            field_type = field_type.lower().strip()
            if field_type not in self.FIELD_TYPES:
                raise ValueError(
                    f"Tipo de campo desconocido: {field_type}"
                )
            validated_fields[field_name] = field_type
        if identifier is None:
            identifier = "id"
        elif identifier not in validated_fields:
            raise ValueError(
                f"El campo identificador '{identifier}' no existe."
            )
        connection = self._ensure_open()
        # Cada tabla recibe un nombre interno único.
        account = connection.execute(
            "SELECT name FROM accounts WHERE id = ?",
            (self.account_id,),
        ).fetchone()
        account_name = re.sub(
            r"[^a-zA-Z0-9]+", "_", account["name"]
        ).strip("_").lower()
        type_name = re.sub(
            r"[^a-zA-Z0-9]+", "_", name
        ).strip("_").lower()
        table_name = (
            f"jarvis_data_{account_name}_{type_name}_{uuid.uuid4().hex}"
        )
        schema_json = json.dumps(
            validated_fields,
            ensure_ascii=False,
            sort_keys=True,
        )
        created_at = datetime.now(timezone.utc).isoformat()
        with connection:
            existing = connection.execute(
                """
                SELECT 1
                FROM _jarvis_types
                WHERE account_id = ? AND type_name = ?
                """,
                (self.account_id, name,),
            ).fetchone()
            if existing:
                raise ValueError(f"El tipo '{name}' ya existe.")
            columns = [
                '"id" INTEGER PRIMARY KEY AUTOINCREMENT'
            ]
            for field_name, field_type in validated_fields.items():
                sql_type = self.FIELD_TYPES[field_type]
                # El identificador ya fue validado.
                unique = (
                    " UNIQUE"
                    if field_name == identifier
                    else ""
                )
                columns.append(f'"{field_name}" {sql_type}{unique}')
            connection.execute(
                f"""
                CREATE TABLE "{table_name}" (
                    {", ".join(columns)}
                )
                """
            )
            connection.execute(
                """
                INSERT INTO _jarvis_types (
                    account_id,
                    type_name,
                    table_name,
                    schema_json,
                    identifier,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (self.account_id, name, table_name, schema_json, identifier, created_at),
            )
        return {
            "name": name,
            "table_name": table_name,
            "fields": validated_fields,
            "identifier": identifier,
            "created_at": created_at,
        }
    def get_type(self, name: str) -> dict | None:
        """Recupera la definición de un tipo de la cuenta activa."""
        self._validate_identifier(name)
        row = self._ensure_open().execute(
            """
            SELECT type_name, table_name, schema_json, created_at, identifier
            FROM _jarvis_types
            WHERE account_id = ? AND type_name = ?
            """,
            (self.account_id, name),
        ).fetchone()
        if row is None:
            return None
        return {
            "name": row["type_name"],
            "table_name": row["table_name"],
            "fields": json.loads(row["schema_json"]),
            "created_at": row["created_at"],
            "identifier": row["identifier"],
        }
    def rename_account(self, account_id: int, new_name: str) -> None:
        if not isinstance(new_name, str) or not new_name.strip():
            raise ValueError("El nombre de la cuenta no puede estar vacío.")
        with self._connection:
            cursor = self._connection.execute(
                """
                UPDATE accounts
                SET name = ?
                WHERE id = ?
                """,
                (new_name.strip(), account_id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"No existe la cuenta con ID {account_id}.")
    def set_default_account(self, account_id: int) -> None:
        with self._connection:
            self._connection.execute(
                "UPDATE accounts SET is_default = 0"
            )
            cursor = self._connection.execute(
                """
                UPDATE accounts
                SET is_default = 1
                WHERE id = ?
                """,
                (account_id,),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"No existe la cuenta con ID {account_id}.")
    def list_types(self) -> list[dict]:
        """Devuelve los tipos de la cuenta activa."""
        rows = self._ensure_open().execute(
            """
            SELECT type_name, table_name, schema_json, created_at
            FROM _jarvis_types
            WHERE account_id = ?
            ORDER BY type_name
            """,
            (self.account_id,),
        ).fetchall()
        return [
            {
                "name": row["type_name"],
                "table_name": row["table_name"],
                "fields": json.loads(row["schema_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]
    def close(self) -> None:
        """Cierra la conexión con la base de datos."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
    def _get_type_metadata(self, name: str) -> dict:
        """Obtiene los metadatos de un tipo de la cuenta activa."""
        self._validate_identifier(name)
        row = self._ensure_open().execute(
            """
            SELECT type_name, table_name, schema_json, identifier, created_at
            FROM _jarvis_types
            WHERE account_id = ? AND type_name = ?
            """,
            (self.account_id, name),
        ).fetchone()
        if row is None:
            raise ValueError(f"El tipo '{name}' no existe en esta cuenta.")
        return {
            "name": row["type_name"],
            "table_name": row["table_name"],
            "fields": json.loads(row["schema_json"]),
            "identifier": row["identifier"],
            "created_at": row["created_at"],
        }
    def _validate_object_data(
        self,
        metadata: dict,
        data: Mapping,
        partial: bool = False,
    ) -> dict:
        """Valida los campos y valores de un objeto."""
        if not isinstance(data, Mapping):
            raise TypeError("Los datos deben ser un diccionario.")
        fields = metadata["fields"]
        validated = {}
        for field_name, value in data.items():
            if field_name not in fields:
                raise ValueError(
                    f"El campo '{field_name}' no existe en "
                    f"el tipo '{metadata['name']}'."
                )
            field_type = fields[field_name]
            if value is None:
                validated[field_name] = None
                continue
            if field_type == "text" and not isinstance(value, str):
                raise TypeError(f"'{field_name}' debe ser texto.")
            if field_type == "integer":
                if isinstance(value, bool) or not isinstance(value, int):
                    raise TypeError(f"'{field_name}' debe ser entero.")
            if field_type == "real":
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise TypeError(f"'{field_name}' debe ser numérico.")
            if field_type == "boolean" and not isinstance(value, bool):
                raise TypeError(f"'{field_name}' debe ser booleano.")
            if field_type in ("date", "datetime") and not isinstance(value, str):
                raise TypeError(f"'{field_name}' debe ser una cadena.")
            if field_type == "json":
                try:
                    json.dumps(value)
                except (TypeError, ValueError) as exc:
                    raise TypeError(
                        f"'{field_name}' no contiene JSON válido."
                    ) from exc
                value = json.dumps(value, ensure_ascii=False)
            if field_type == "boolean":
                value = int(value)
            validated[field_name] = value
        if not partial:
            identifier = metadata["identifier"]
            if identifier != "id" and identifier not in validated:
                raise ValueError(
                    f"Falta el campo identificador '{identifier}'."
                )
        return validated
    def create_object(self, type_name: str, data: Mapping) -> dict:
        """Crea un objeto dentro de un tipo dinámico."""
        metadata = self._get_type_metadata(type_name)
        values = self._validate_object_data(metadata, data)
        fields = list(values)
        if not fields:
            raise ValueError("El objeto no contiene campos.")
        columns = ", ".join(f'"{field}"' for field in fields)
        placeholders = ", ".join("?" for _ in fields)
        with self._ensure_open() as connection:
            cursor = connection.execute(
                f"""
                INSERT INTO "{metadata['table_name']}"
                ({columns})
                VALUES ({placeholders})
                """,
                list(values.values()),
            )
            object_id = cursor.lastrowid
        return self.get_object(type_name, object_id)
    def get_object(self, type_name: str, identifier) -> dict | None:
        """Busca un objeto por ID o por su campo identificador."""
        metadata = self._get_type_metadata(type_name)
        field = metadata["identifier"]
        if isinstance(identifier, bool):
            raise TypeError("El identificador no puede ser booleano.")
        if isinstance(identifier, int):
            field = "id"
        else:
            field = metadata["identifier"]
        row = self._ensure_open().execute(
            f"""
            SELECT *
            FROM "{metadata['table_name']}"
            WHERE "{field}" = ?
            """,
            (identifier,),
        ).fetchone()
        if row is None:
            return None
        result = dict(row)
        for field_name, field_type in metadata["fields"].items():
            if result[field_name] is None:
                continue
            if field_type == "boolean":
                result[field_name] = bool(result[field_name])
            elif field_type == "json":
                result[field_name] = json.loads(result[field_name])
        return result
    def get_objects(self, type_name: str) -> list[dict]:
        """Recupera todos los objetos de un tipo."""
        metadata = self._get_type_metadata(type_name)
        rows = self._ensure_open().execute(
            f'SELECT * FROM "{metadata["table_name"]}" ORDER BY id'
        ).fetchall()
        objects = []
        for row in rows:
            result = dict(row)
            for field_name, field_type in metadata["fields"].items():
                if result[field_name] is None:
                    continue
                if field_type == "boolean":
                    result[field_name] = bool(result[field_name])
                elif field_type == "json":
                    result[field_name] = json.loads(result[field_name])
            objects.append(result)
        return objects
    def edit_type(
        self,
        name: str,
        fields: Mapping[str, str],
        identifier: str | None = None,
    ) -> dict:
        """Modifica la estructura de un tipo conservando sus registros."""
        metadata = self._get_type_metadata(name)
        if not isinstance(fields, Mapping) or not fields:
            raise ValueError("Se necesita al menos un campo.")
        validated_fields = {}
        for field_name, field_type in fields.items():
            self._validate_identifier(field_name)
            if field_name.lower() == "id":
                raise ValueError("'id' es un campo reservado.")
            if not isinstance(field_type, str):
                raise TypeError("El tipo de campo debe ser texto.")
            field_type = field_type.lower().strip()
            if field_type not in self.FIELD_TYPES:
                raise ValueError(f"Tipo desconocido: {field_type}")
            validated_fields[field_name] = field_type
        identifier = identifier or metadata["identifier"]
        if identifier != "id" and identifier not in validated_fields:
            raise ValueError("El campo identificador no existe.")
        connection = self._ensure_open()
        old_table = metadata["table_name"]
        new_table = f"_jarvis_temp_{uuid.uuid4().hex}"
        columns = ['"id" INTEGER PRIMARY KEY AUTOINCREMENT']
        for field_name, field_type in validated_fields.items():
            sql_type = self.FIELD_TYPES[field_type]
            unique = (
                " UNIQUE"
                if field_name == identifier
                else ""
            )
            columns.append(
                f'"{field_name}" {sql_type}{unique}'
            )
        common_fields = [
            field for field in validated_fields
            if field in metadata["fields"]
            and metadata["fields"][field] == validated_fields[field]
        ]
        with connection:
            connection.execute(
                f'CREATE TABLE "{new_table}" ({", ".join(columns)})'
            )
            if common_fields:
                names = ", ".join(f'"{field}"' for field in common_fields)
                connection.execute(
                    f"""
                    INSERT INTO "{new_table}" (id, {names})
                    SELECT id, {names}
                    FROM "{old_table}"
                    """
                )
            else:
                connection.execute(
                    f"""
                    INSERT INTO "{new_table}" (id)
                    SELECT id FROM "{old_table}"
                    """
                )
            connection.execute(f'DROP TABLE "{old_table}"')
            connection.execute(
                f'ALTER TABLE "{new_table}" RENAME TO "{old_table}"'
            )
            connection.execute(
                """
                UPDATE _jarvis_types
                SET schema_json = ?, identifier = ?
                WHERE account_id = ? AND type_name = ?
                """,
                (
                    json.dumps(
                        validated_fields,
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                    identifier,
                    self.account_id,
                    name,
                ),
            )
        return self._get_type_metadata(name)
    def delete_type(self, name: str) -> bool:
        """Elimina un tipo y todos sus registros."""
        metadata = self._get_type_metadata(name)
        connection = self._ensure_open()
        with connection:
            connection.execute(
                f'DROP TABLE "{metadata["table_name"]}"'
            )
            connection.execute(
                "DELETE FROM _jarvis_types WHERE account_id = ? AND type_name = ?",
                (self.account_id, name,),
            )
        return True
    def edit_object(
        self,
        type_name: str,
        identifier: int | str,
        changes: Mapping[str, object],
    ) -> dict | None:
        """Modifica un objeto existente."""
        metadata = self._get_type_metadata(type_name)
        if isinstance(identifier, bool) or not isinstance(identifier, (int, str)):
            raise TypeError("El identificador debe ser un entero o texto.")
        if not isinstance(changes, Mapping):
            raise TypeError("Los cambios deben proporcionarse como un diccionario.")
        if not changes:
            raise ValueError("No se proporcionaron cambios.")
        identifier_field = metadata["identifier"]
        if "id" in changes or identifier_field in changes:
            raise ValueError("No se permite modificar el identificador.")
        validated = self._validate_object_data(
            metadata,
            changes,
            partial=True,
        )
        if not validated:
            raise ValueError("No hay campos válidos para actualizar.")
        field = "id" if isinstance(identifier, int) else identifier_field
        columns = ", ".join(
            f'"{name}" = ?'
            for name in validated
        )
        values = tuple(validated.values()) + (identifier,)
        cursor = self._ensure_open().execute(
            f"""
            UPDATE "{metadata['table_name']}"
            SET {columns}
            WHERE "{field}" = ?
            """,
            values,
        )
        self._ensure_open().commit()
        if cursor.rowcount == 0:
            raise ValueError(
                f"No existe el objeto con identificador '{identifier}'."
            )
        return self.get_object(type_name, identifier)
    def delete_object(
        self,
        type_name: str,
        identifier: int | str,
    ) -> bool:
        """Elimina un objeto existente."""
        metadata = self._get_type_metadata(type_name)
        if isinstance(identifier, bool) or not isinstance(identifier, (int, str)):
            raise TypeError("El identificador debe ser un entero o texto.")
        field = "id" if isinstance(identifier, int) else metadata["identifier"]
        cursor = self._ensure_open().execute(
            f"""
            DELETE FROM "{metadata['table_name']}"
            WHERE "{field}" = ?
            """,
            (identifier,),
        )
        self._ensure_open().commit()
        return cursor.rowcount > 0