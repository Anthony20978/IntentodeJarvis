import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .config import DATABASE_PATH
from .datatypes import DataTypeManager
from .ai.structures import Action, ActionPlan
from contextlib import closing
class PlanStore:
    """Gestiona los planes de ejecución de una cuenta."""
    TYPE_NAME = "Plan"
    TYPE_FIELDS = {
        "name": "text",
        "actions": "json",
        "parameters": "json",
        "requires_confirmation": "boolean",
        "reason": "text",
        "created_at": "datetime",
        "updated_at": "datetime",
    }
    def __init__(
        self,
        db_path: str | Path | None = None,
        account_id: int | None = None,
    ):
        self.db_path = Path(db_path or DATABASE_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._types = DataTypeManager(
            self.db_path,
            account_id=account_id,
        )
        self.account_id = self._types.account_id
        try:
            self._ensure_plan_type()
            self._migrate_legacy_plans()
        except Exception:
            self.close()
            raise
    def _ensure_plan_type(self) -> None:
        """Crea el tipo Plan si no existe en la cuenta activa."""
        if self._types.get_type(self.TYPE_NAME) is None:
            self._types.create_type(
                self.TYPE_NAME,
                self.TYPE_FIELDS,
                identifier="name",
            )
    def _ensure_open(self) -> None:
        """Comprueba que el almacenamiento siga abierto."""
        if self._types is None:
            raise RuntimeError("PlanStore está cerrado.")
    def _migrate_legacy_plans(self) -> None:
        """Importa planes antiguos a la cuenta predeterminada."""
        with closing(sqlite3.connect(self.db_path)) as connection:
            default = connection.execute(
                "SELECT id FROM accounts WHERE is_default = 1"
            ).fetchone()
            if default is None or default[0] != self.account_id:
                return
            exists = connection.execute(
                """
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'plans'
                """
            ).fetchone()
            if exists is None:
                return
            rows = connection.execute(
                "SELECT * FROM plans ORDER BY id"
            ).fetchall()
        for row in rows:
            name = row[1]
            if self._types.get_object(self.TYPE_NAME, name) is not None:
                continue
            self._types.create_object(
                self.TYPE_NAME,
                {
                    "name": name,
                    "actions": json.loads(row[2]),
                    "parameters": json.loads(row[3]),
                    "requires_confirmation": bool(row[4]),
                    "reason": row[5],
                    "created_at": row[6],
                    "updated_at": row[7],
                },
            )
    @staticmethod
    def _validate_name(name: str) -> str:
        """Valida y normaliza el nombre del plan."""
        if not isinstance(name, str):
            raise TypeError("El nombre del plan debe ser texto.")
        if not name.strip():
            raise ValueError("El nombre del plan no puede estar vacío.")
        return name.strip()
    @staticmethod
    def _serialize_plan(plan: ActionPlan) -> dict:
        """Valida un ActionPlan y prepara sus datos."""
        if not isinstance(plan, ActionPlan):
            raise TypeError("plan debe ser una instancia de ActionPlan.")
        if not isinstance(plan.actions, list):
            raise TypeError("actions debe ser una lista.")
        if not all(isinstance(action, Action) for action in plan.actions):
            raise TypeError(
                "Todas las acciones deben ser instancias de Action."
            )
        if not isinstance(plan.parameters, dict):
            raise TypeError("parameters debe ser un diccionario.")
        if not isinstance(plan.requires_confirmation, bool):
            raise TypeError("requires_confirmation debe ser booleano.")
        if not isinstance(plan.reason, str):
            raise TypeError("reason debe ser texto.")
        actions = [
            {"name": action.name, "parameters": action.parameters}
            for action in plan.actions
        ]
        try:
            json.dumps(actions, ensure_ascii=False)
            json.dumps(plan.parameters, ensure_ascii=False)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "Los datos del plan deben ser compatibles con JSON."
            ) from error
        return {
            "actions": actions,
            "parameters": plan.parameters,
            "requires_confirmation": plan.requires_confirmation,
            "reason": plan.reason,
        }
    @staticmethod
    def _deserialize_plan(data: dict) -> ActionPlan:
        """Reconstruye un ActionPlan desde los datos guardados."""
        actions = [
            Action(name=item["name"], parameters=item["parameters"])
            for item in data["actions"]
        ]
        return ActionPlan(
            actions=actions,
            parameters=data["parameters"],
            requires_confirmation=data["requires_confirmation"],
            reason=data["reason"],
        )
    def save_plan(self, name: str, plan: ActionPlan) -> int:
        """Guarda un plan y devuelve su ID."""
        self._ensure_open()
        name = self._validate_name(name)
        data = self._serialize_plan(plan)
        if self._types.get_object(self.TYPE_NAME, name) is not None:
            raise ValueError(f"Ya existe un plan llamado '{name}'.")
        now = datetime.now(timezone.utc).isoformat()
        saved = self._types.create_object(
            self.TYPE_NAME,
            {
                "name": name,
                **data,
                "created_at": now,
                "updated_at": now,
            },
        )
        return saved["id"]
    def get_plan(self, name: str) -> ActionPlan | None:
        """Recupera un plan por nombre."""
        self._ensure_open()
        name = self._validate_name(name)
        data = self._types.get_object(self.TYPE_NAME, name)
        return None if data is None else self._deserialize_plan(data)
    def list_plans(self) -> list[dict]:
        """Lista los planes de la cuenta activa."""
        self._ensure_open()
        plans = self._types.get_objects(self.TYPE_NAME)
        plans.sort(key=lambda plan: plan["name"].casefold())
        return [
            {
                "id": plan["id"],
                "name": plan["name"],
                "reason": plan["reason"],
                "created_at": plan["created_at"],
                "updated_at": plan["updated_at"],
            }
            for plan in plans
        ]
    def update_plan(self, name: str, plan: ActionPlan) -> bool:
        """Actualiza un plan existente."""
        self._ensure_open()
        name = self._validate_name(name)
        data = self._serialize_plan(plan)
        if self._types.get_object(self.TYPE_NAME, name) is None:
            return False
        data["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._types.edit_object(self.TYPE_NAME, name, data)
        return True
    def delete_plan(self, name: str) -> bool:
        """Elimina un plan por nombre."""
        self._ensure_open()
        name = self._validate_name(name)
        return self._types.delete_object(self.TYPE_NAME, name)
    def close(self) -> None:
        """Cierra el almacenamiento."""
        if self._types is not None:
            self._types.close()
            self._types = None
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        self.close()