from datetime import datetime, timezone
from collections.abc import Callable
from . import memory
import os
from .ai.background_tasks import BackgroundTaskManager
from .ai.core import AICore
from .ai.integrations_registry import IntegrationRegistry
from .ai.structures import (
    InputData,
    Action,
    ActionPlan,
    AnalysisResult,
    AnalysisBatch,
)
import re
from .datatypes import DataTypeManager
from .plan_store import PlanStore
IntegrationHandler = Callable[[dict], str]
def _handle_account_command(command: str):
    command = command.strip()
    # Crear cuenta
    match = re.fullmatch(r"crear cuenta\s+(.+)", command)
    if match:
        name = match.group(1).strip()
        if not name:
            return "Debes indicar un nombre para la cuenta."
        with  DataTypeManager(integration="core") as manager:
            account_id = manager.create_account(name)
        return f"Cuenta '{name}' creada con ID {account_id}."
    # Renombrar cuenta
    if command.startswith("renombrar cuenta"):
        match = re.fullmatch(
            r"renombrar cuenta\s+(\d+)\s+(.+)",
            command,
        )
        if not match:
            return "Formato: renombrar cuenta <ID> <nombre>"
        account_id = int(match.group(1))
        name = match.group(2).strip()
        with  DataTypeManager(integration="core") as manager:
            manager.rename_account(account_id, name)
        return f"Cuenta {account_id} renombrada a '{name}'."
    # Establecer cuenta predeterminada
    match = re.fullmatch(
        r"cuenta predeterminada\s+(\d+)",
        command,
    )
    if match:
        account_id = int(match.group(1))
        with  DataTypeManager(integration="core") as manager:
            manager.set_default_account(account_id)
        return f"La cuenta {account_id} es ahora la predeterminada."
    if command.casefold() == "ver cuentas":
        with  DataTypeManager(integration="core") as manager:
            accounts = manager.list_accounts()
        if not accounts:
            return "No hay cuentas registradas."
        lines = ["Cuentas registradas:"]
        for account in accounts:
            default = " (predeterminada)" if account["is_default"] else ""
            lines.append(
                f"- {account['name']} (ID: {account['id']}){default}"
            )
        return "\n".join(lines)
    match = re.fullmatch(r"borrar cuenta\s+(\d+)", command)
    if match:
        account_id = int(match.group(1))

        with DataTypeManager(
            account_id=_ACTIVE_ACCOUNT_ID
        ) as manager:
            manager.delete_account(account_id)

        return f"Cuenta {account_id} y sus datos fueron eliminados."
    return None
def _switch_account(command: str) -> str | None:
    """Cambia la cuenta activa de JARVIS."""
    global _ACTIVE_ACCOUNT_ID
    match = re.fullmatch(
        r"(?:usar cuenta|cambiar cuenta)\s+(.+)",
        command.strip(),
        re.IGNORECASE,
    )
    if not match:
        return None
    account_name = match.group(1).strip()
    try:
        with  DataTypeManager(integration="core") as manager:
            account_id = manager.get_account_id_by_name(account_name)
        if account_id is None:
            return f"No existe una cuenta llamada '{account_name}'."
        _ACTIVE_ACCOUNT_ID = account_id
        return f"Cuenta activa cambiada a '{account_name}'."
    except (ValueError, RuntimeError) as error:
        return str(error)
def _begin_group_selection(start: int, stop: int) -> str:
    """Solicita el grupo donde se ejecutarán las acciones autorizadas."""
    global _PENDING_GROUP_SELECTION
    groups = _BACKGROUND_TASKS.get_groups()
    if not groups:
        return "No hay grupos disponibles."
    _PENDING_GROUP_SELECTION = {
        "start": start,
        "stop": stop,
        "groups": groups,
    }
    lines = [
        "¿A qué grupo deseas enviar las acciones?",
        "Puedes responder con el número o el nombre del grupo.",
        "",
    ]
    for index, group in enumerate(groups, start=1):
        lines.append(
            f"{index}. {group.name} "
            f"({group.max_workers} trabajadores)"
        )
    return "\n".join(lines)
def _handle_pending_group_selection(command: str) -> str:
    """Resuelve la selección y envía las acciones al grupo."""
    global _PENDING_GROUP_SELECTION
    global _PENDING_PLAN, _PENDING_ACTION_INDEX
    pending = _PENDING_GROUP_SELECTION
    groups = pending["groups"]
    selection = command.strip()
    if selection.casefold() == "cancelar":
        _PENDING_GROUP_SELECTION = None
        _PENDING_PLAN = None
        _PENDING_ACTION_INDEX = 0
        return "Envío de acciones cancelado."
    group = next(
        (
            item for item in groups
            if item.name.casefold() == selection.casefold()
            or item.id == selection
        ),
        None,
    )
    if group is None and selection.isdigit():
        index = int(selection) - 1
        if 0 <= index < len(groups):
            group = groups[index]
    if group is None:
        return (
            "Grupo no válido. Escribe su nombre, su número "
            "o 'cancelar'."
        )
    plan = _PENDING_PLAN
    start = pending["start"]
    stop = pending["stop"]
    submitted = []
    try:
        for index in range(start, stop):
            action = plan.actions[index]
            action_plan = ActionPlan(
                actions=[action],
                requires_confirmation=True,
                reason=plan.reason,
            )
            def execute(plan=action_plan):
                result = _AI_CORE.execute_plan(
                    plan,
                    confirmed=True,
                )
                if not result.success:
                    raise RuntimeError(
                        result.error or "Error de ejecución."
                    )
                return result.output
            task_id = _BACKGROUND_TASKS.submit_task(
                execute,
                name=action.name,
                group_id=group.id,
            )
            submitted.append(task_id)
    except Exception as error:
        _PENDING_GROUP_SELECTION = None
        _PENDING_PLAN = None
        _PENDING_ACTION_INDEX = 0
        return (
            f"No se pudieron enviar todas las acciones: {error}\n"
            f"Acciones enviadas: {len(submitted)}"
        )
    _PENDING_GROUP_SELECTION = None
    _PENDING_PLAN = None
    _PENDING_ACTION_INDEX = 0
    return (
        f"{len(submitted)} acción(es) enviada(s) al grupo "
        f"'{group.name}'.\n"
        + "\n".join(f"ID de tarea: {task_id}" for task_id in submitted)
    )
def _clear(parameters: dict | None = None) -> str:
    """Limpia la terminal."""
    os.system("cls" if os.name == "nt" else "clear")
    return "Terminal limpiada."
def _save_memory(key: str, value: str) -> str:
    """Guarda información en la memoria persistente."""
    with memory.MemoryStore(
        memory.DATABASE_PATH,
        account_id=_ACTIVE_ACCOUNT_ID,
    ) as store:
        store.remember(key, value)
    return f"He guardado: {key}."
def _get_memory(key: str) -> str:
    """Recupera información de la memoria persistente."""
    with memory.MemoryStore(
        memory.DATABASE_PATH,
        account_id=_ACTIVE_ACCOUNT_ID,
    ) as store:
        result = store.recall(key)
    if result is None:
        return "No encuentro esa información en mi memoria."
    return result
def _show_help(parameters: dict) -> str:
    """Devuelve los comandos disponibles."""
    return (
        "Comandos disponibles:\n"
        "- recuerda clave: valor: Guarda información en la memoria.\n"
        "- recupera clave: Recupera información de la memoria.\n"
        "- ayuda: Muestra los comandos disponibles.\n"
        "- salir: Cierra JARVIS.\n"
        "- ver integraciones: Muestra las integraciones disponibles.\n"
        "- ver planes: Muestra los planes guardados.\n"
        "- editar_plan [nombre]: Edita un plan guardado.\n"
        "- eliminar_plan [nombre]: Elimina un plan guardado.\n"
        "- ejecutar_plan [nombre]: Ejecuta un plan guardado.\n"
        "- ver grupos: Muestra los grupos de tareas.\n"
        "- crear grupo <nombre>: Crea un grupo.\n"
        "- crear grupo <nombre> con <n> trabajadores: "
        "Crea un grupo con una cantidad de trabajadores.\n"
        "- eliminar grupo <nombre o ID>: Elimina un grupo vacío.\n"
        "- configurar grupo <nombre o ID> trabajadores <n>: "
        "Modifica sus trabajadores.\n"
        "- ver tareas <nombre o ID>: Muestra las tareas de un grupo.\n"
        "- cancelar tarea <task_id>: Cancela una tarea pendiente.\n"
        "- G o Guardar: Guarda el plan pendiente.\n"
        "- clear: limpia la pantalla de la terminal.\n"
        "- crear cuenta [nombre]: crea una cuenta nueva y devuelve su ID.\n"
        "- renombrar cuenta [id] [nuevo nombre]: cambia el nombre de una cuenta.\n"
        "- cuenta predeterminada [id]: establece la cuenta con la que se inicia JARVIS.\n"
        "- usar cuenta [nombre]: cambia la cuenta activa.\n"
        "- ver cuentas: muestra las cuentas existentes con su nombre e ID.\n"
        "-"
    )
def _exit_jarvis(parameters: dict) -> str:
    """Responde a una solicitud de salida."""
    return "Hasta pronto."
def _store_memory(parameters: dict) -> str:
    """Ejecuta la acción de guardar un recuerdo."""
    key = parameters.get("key")
    value = parameters.get("value")
    if not isinstance(key, str) or not isinstance(value, str):
        raise ValueError(
            "Faltan los datos necesarios para guardar el recuerdo."
        )
    return _save_memory(key, value)
def _retrieve_memory(parameters: dict) -> str:
    """Ejecuta la acción de recuperar un recuerdo."""
    key = parameters.get("key")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("No se indicó qué recuerdo recuperar.")
    return _get_memory(key)
def _see_copy(parameters: dict) -> str:
    """Muestra las integraciones externas y sus metadatos."""
    builtin_commands = {
        "show_help",
        "exit",
        "store_memory",
        "retrieve_memory",
        "see_integrations",
        "clear"
    }
    handlers = dict(sorted(_INTEGRATIONS.get_handlers().items()))
    integrations = [
        name for name in handlers
        if name not in builtin_commands
    ]
    if not integrations:
        return "No hay integraciones externas disponibles."
    lines = ["Integraciones disponibles:"]
    for name in sorted(integrations):
        definition = _INTEGRATIONS.get_definition(name)
        if definition.visible:
            lines.append(f"\n- {name}")
            if definition is None:
                lines.append("  Sin metadatos disponibles.")
                continue
            lines.append(f"  Descripción: {definition.description}")
            lines.append(f"  Versión: {definition.version}")
            if definition.parameters:
                lines.append("  Parámetros:")
                for parameter in definition.parameters:
                    required = (
                        "obligatorio"
                        if parameter.required
                        else "opcional"
                    )
                    lines.append(
                        f"    - {parameter.name} "
                        f"({parameter.type.__name__}, {required}): "
                        f"{parameter.description}"
                        f" Bandera: {parameter.flag}"
                    )
            else:
                lines.append("  Sin parámetros.")
    return "\n".join(lines)
# Registro central de las funciones que JARVIS puede ejecutar.
_INTEGRATIONS = IntegrationRegistry({
    "show_help": _show_help,
    "exit": _exit_jarvis,
    "store_memory": _store_memory,
    "retrieve_memory": _retrieve_memory,
    "see_integrations": _see_copy,
    "clear": _clear
})
_AI_CORE = AICore(handlers=_INTEGRATIONS.get_handlers(), integration_definitions=_INTEGRATIONS.get_definitions())
_BACKGROUND_TASKS = BackgroundTaskManager()
_PENDING_PLAN: ActionPlan | None = None
_PENDING_GROUP_SELECTION: dict | None = None
_PENDING_INTEGRATION: dict | None = None
_PENDING_ACTION_INDEX = 0
_ACTIVE_ACCOUNT_ID = None
# Operaciones pendientes relacionadas con los planes guardados.
_PENDING_OPERATION: dict | None = None
def _sync_integrations() -> None:
    """Actualiza los manejadores disponibles para el núcleo de IA."""
    _AI_CORE._handlers = _INTEGRATIONS.get_handlers()
    _AI_CORE._integration_definitions = _INTEGRATIONS.get_definitions()
def register_integration(
    name: str,
    handler: IntegrationHandler,
    *,
    replace: bool = False,
) -> None:
    """Registra una integración."""
    _INTEGRATIONS.register(name, handler, replace=replace)
    _sync_integrations()
def unregister_integration(name: str) -> bool:
    """Elimina una integración y actualiza el núcleo de IA."""
    removed = _INTEGRATIONS.unregister(name)
    if removed:
        _sync_integrations()
    return removed
def get_integrations() -> dict[str, IntegrationHandler]:
    """Devuelve una copia de las funciones disponibles."""
    return _INTEGRATIONS.get_handlers()
def _has_understood_instruction(
    analysis: AnalysisResult | AnalysisBatch,
) -> bool:
    """Comprueba si alguna instrucción fue comprendida."""
    results = (
        analysis.results
        if isinstance(analysis, AnalysisBatch)
        else [analysis]
    )
    return any(result.understood for result in results)
def _format_notifications(notifications) -> str:
    """Agrupa las notificaciones por grupo y construye sus informes."""
    if not notifications:
        return ""
    groups = {}
    for notification in notifications:
        try:
            group = _BACKGROUND_TASKS.get_group(notification.group_id)
            group_name = group.name
        except (KeyError, ValueError):
            group_name = notification.group_id
        groups.setdefault(group_name, []).append(notification)
    lines = []
    for group_name, group_notifications in groups.items():
        lines.append(f"[informe de notificacion: {group_name}]")
        for notification in group_notifications:
            lines.append(
                f"{notification.name}: {notification.status.value.upper()}"
            )
            if notification.status.value == "completed":
                lines.append(f"Respuesta: {notification.result}")
            elif notification.status.value == "failed":
                lines.append(f"Error: {notification.error}")
        lines.append("")
    return "\n".join(lines).strip()
def _append_notification_report(response: str) -> str:
    """Añade las notificaciones pendientes al final de una respuesta."""
    notifications = _BACKGROUND_TASKS.get_notifications()
    report = _format_notifications(notifications)
    if not report:
        return response
    return f"{response}\n\n{report}" if response else report
def _requires_confirmation(
    analysis: AnalysisResult | AnalysisBatch,
) -> bool:
    """Determina si alguna instrucción requiere autorización."""
    results = (
        analysis.results
        if isinstance(analysis, AnalysisBatch)
        else [analysis]
    )
    safe_intents = {
        "help",
        "exit",
        "recall",
        "see_integrations",
        "clear"
    }
    return any(
        result.understood
        and not (
            result.intent in safe_intents
            or (
                result.intent == "integration"
                and result.entities.get("integration") == "see_integrations"
            )
        )
        for result in results
    )
def _list_saved_plans() -> str:
    """Muestra los planes almacenados."""
    with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
        plans = store.list_plans()
    if not plans:
        return "No hay planes guardados."
    lines = ["Planes guardados:"]
    for plan in plans:
        lines.append(f"- {plan['name']}: {plan['reason']}")
    return "\n".join(lines)
def _begin_edit_plan(name: str = "") -> str:
    """Inicia la edición de un plan guardado."""
    global _PENDING_OPERATION
    if not name:
        _PENDING_OPERATION = {"type": "edit_select"}
        return "¿Qué plan deseas editar? Escribe su nombre."
    with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
        plan = store.get_plan(name)
    if plan is None:
        return f"No existe un plan llamado '{name}'."
    if not plan.actions:
        return "El plan no contiene acciones que puedan editarse."
    lines = [f"Acciones del plan '{name}':"]
    for index, action in enumerate(plan.actions, start=1):
        lines.append(f"{index}. {action.name}")
        for key, value in action.parameters.items():
            lines.append(f"   {key} = {value}")
    lines.extend((
        "",
        "Puedes modificar parámetros con el formato:",
        "número_de_acción.nombre_del_parámetro",
        "Ejemplo: 1.city",
        "",
        "También podrás agregar o eliminar acciones.",
    ))
    _PENDING_OPERATION = {
        "type": "edit_target",
        "name": name,
        "plan": plan,
    }
    return "\n".join(lines)
def _format_edit_menu(name: str, plan: ActionPlan) -> str:
    """Muestra las acciones y opciones de edición."""
    lines = [f"Edición del plan '{name}':"]
    if not plan.actions:
        lines.append("El plan no contiene acciones.")
    else:
        for index, action in enumerate(plan.actions, start=1):
            lines.append(f"{index}. {action.name}")
            for key, value in action.parameters.items():
                lines.append(f"   {key} = {value}")
    lines.extend((
        "",
        "Comandos disponibles:",
        "editar 1",
        "agregar",
        "eliminar 1",
        "listar",
        "guardar",
        "cancelar",
    ))
    return "\n".join(lines)
def _begin_delete_plan(name: str = "") -> str:
    """Inicia la eliminación de un plan guardado."""
    global _PENDING_OPERATION
    if not name:
        _PENDING_OPERATION = {"type": "delete_select"}
        return "¿Qué plan deseas eliminar? Escribe su nombre."
    with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
        deleted = store.delete_plan(name)
    if not deleted:
        return f"No existe un plan llamado '{name}'."
    return f"El plan '{name}' ha sido eliminado."
def _begin_execute_plan(name: str = "") -> str:
    """Recupera un plan guardado y solicita autorización."""
    global _PENDING_PLAN, _PENDING_ACTION_INDEX
    global _PENDING_OPERATION
    if not name:
        _PENDING_OPERATION = {"type": "execute_select"}
        return "¿Qué plan deseas ejecutar? Escribe su nombre."
    with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
        plan = store.get_plan(name)
    if plan is None:
        return f"No existe un plan llamado '{name}'."
    if not plan.actions:
        return "El plan guardado no contiene acciones."
    # Los planes recuperados siempre requieren autorización.
    plan.requires_confirmation = True
    _PENDING_PLAN = plan
    _PENDING_ACTION_INDEX = 0
    return _format_action_plan(plan)
def _convert_parameter_value(
    action_name: str,
    parameter_name: str,
    value: str,
):
    """Convierte un parámetro según los metadatos de su integración."""
    definition = _INTEGRATIONS.get_definition(action_name)
    if definition is None:
        return value
    parameter = next(
        (
            item
            for item in definition.parameters
            if item.name == parameter_name
        ),
        None,
    )
    if parameter is None:
        return value
    target_type = parameter.type
    if target_type is bool:
        normalized = value.casefold()
        if normalized in {"true", "verdadero", "si", "sí", "1"}:
            return True
        if normalized in {"false", "falso", "no", "0"}:
            return False
        raise ValueError("Introduce un valor booleano válido.")
    try:
        return target_type(value)
    except (ValueError, TypeError) as error:
        raise ValueError(
            f"El valor debe ser de tipo {target_type.__name__}."
        ) from error
def _add_action_to_plan(operation: dict, action_name: str) -> str:
    """Prepara una acción nueva para incorporarla a un plan."""
    global _PENDING_OPERATION
    if action_name not in _INTEGRATIONS.get_handlers():
        return f"No existe una acción llamada '{action_name}'."
    definition = _INTEGRATIONS.get_definition(action_name)
    plan = operation["plan"]
    missing = []
    parameters = {}
    if definition is not None:
        missing = [
            parameter.name
            for parameter in definition.parameters
            if parameter.required
        ]
    pending = {
        "action": action_name,
        "parameters": parameters,
        "missing": missing,
    }
    if missing:
        _PENDING_OPERATION = {
            **operation,
            "type": "edit_add_parameter",
            "pending": pending,
        }
        return _prompt_edit_add_parameter(_PENDING_OPERATION)
    plan.actions.append(Action(action_name, parameters))
    with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
        updated = store.update_plan(operation["name"], plan)
    if not updated:
        plan.actions.pop()
        return "No se pudo actualizar el plan."
    _PENDING_OPERATION = {
        **operation,
        "type": "edit_target",
    }
    return f"Acción '{action_name}' agregada correctamente."
def _prompt_edit_add_parameter(operation: dict) -> str:
    """Solicita el siguiente parámetro obligatorio de una acción."""
    pending = operation["pending"]
    parameter_name = pending["missing"][0]
    definition = _INTEGRATIONS.get_definition(pending["action"])
    parameter = next(
        item for item in definition.parameters
        if item.name == parameter_name
    )
    return (
        f"Necesito '{parameter.name}' "
        f"({parameter.type.__name__}): "
        f"{parameter.description}\n"
        "Introduce su valor o escribe 'cancelar'."
    )
def _handle_plan_operation(command: str) -> str:
    """Procesa los pasos pendientes de gestión de planes."""
    global _PENDING_OPERATION
    operation = _PENDING_OPERATION
    if operation is None:
        return "No hay ninguna operación pendiente."
    value = command.strip()
    if value.casefold() == "cancelar":
        _PENDING_OPERATION = None
        return "Operación cancelada."
    if not value:
        return "Debes introducir un valor."
    operation_type = operation["type"]
    try:
        if operation_type == "save_name":
            with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
                store.save_plan(value, _PENDING_PLAN)
            _PENDING_OPERATION = None
            return f"Plan guardado como '{value}'."
        if operation_type == "edit_select":
            _PENDING_OPERATION = None
            return _begin_edit_plan(value)
        if operation_type == "edit_target":
            plan = operation["plan"]
            normalized = value.casefold()
            if normalized == "listar":
                return _format_edit_menu(operation["name"], plan)
            if normalized == "agregar":
                available = sorted(_INTEGRATIONS.get_handlers())
                _PENDING_OPERATION = {
                    **operation,
                    "type": "edit_add_select",
                }
                return (
                    "¿Qué acción deseas agregar?\n"
                    + "\n".join(f"- {name}" for name in available)
                )
            if normalized.startswith("agregar "):
                action_name = value[len("agregar "):].strip()
                return _add_action_to_plan(
                    operation,
                    action_name,
                )
            if normalized.startswith("eliminar "):
                try:
                    index = int(value.split(maxsplit=1)[1]) - 1
                except (ValueError, IndexError):
                    return "Indica el número. Ejemplo: eliminar 1"
                if not 0 <= index < len(plan.actions):
                    return "El número de acción no es válido."
                plan.actions.pop(index)
                with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
                    updated = store.update_plan(operation["name"], plan)
                if not updated:
                    return "No se pudo actualizar el plan."
                return "Acción eliminada correctamente.\n" + _format_edit_menu(
                    operation["name"], plan
                )
            try:
                action_number, parameter_name = value.split(".", 1)
                action_index = int(action_number) - 1
            except ValueError:
                return (
                    "Formato incorrecto. Usa 1.city, agregar "
                    "o eliminar 1."
                )
            if not 0 <= action_index < len(plan.actions):
                return "El número de acción no es válido."
            action = plan.actions[action_index]
            if parameter_name not in action.parameters:
                return "Ese parámetro no existe en la acción seleccionada."
            _PENDING_OPERATION = {
                "type": "edit_value",
                "name": operation["name"],
                "plan": plan,
                "action_index": action_index,
                "parameter": parameter_name,
            }
            return f"Nuevo valor para '{parameter_name}':"
        if operation_type == "edit_add_select":
            return _add_action_to_plan(operation, value)
        if operation_type == "edit_add_parameter":
            plan = operation["plan"]
            pending = operation["pending"]
            parameter_name = pending["missing"][0]
            converted = _convert_parameter_value(
                pending["action"],
                parameter_name,
                value,
            )
            pending["parameters"][parameter_name] = converted
            pending["missing"].pop(0)
            if pending["missing"]:
                return _prompt_edit_add_parameter(operation)
            action = Action(
                pending["action"],
                pending["parameters"],
            )
            plan.actions.append(action)
            with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
                updated = store.update_plan(operation["name"], plan)
            if not updated:
                plan.actions.pop()
                _PENDING_OPERATION = None
                return "No se pudo actualizar el plan."
            _PENDING_OPERATION = {
                **operation,
                "type": "edit_target",
            }
            return (
                f"Acción '{pending['action']}' agregada correctamente.\n"
                + _format_edit_menu(operation["name"], plan)
            )
        if operation_type == "edit_value":
            plan = operation["plan"]
            action = plan.actions[operation["action_index"]]
            parameter_name = operation["parameter"]
            new_value = _convert_parameter_value(
                action.name,
                parameter_name,
                value,
            )
            action.parameters[parameter_name] = new_value
            with PlanStore(account_id=_ACTIVE_ACCOUNT_ID) as store:
                updated = store.update_plan(operation["name"], plan)
            _PENDING_OPERATION = None
            if not updated:
                return "El plan ya no existe."
            return f"Plan '{operation['name']}' actualizado correctamente."
        if operation_type == "delete_select":
            _PENDING_OPERATION = None
            return _begin_delete_plan(value)
        if operation_type == "execute_select":
            _PENDING_OPERATION = None
            return _begin_execute_plan(value)
    except (ValueError, TypeError) as error:
        return str(error)
    except Exception:
        _PENDING_OPERATION = None
        return "Ha ocurrido un error al gestionar el plan."
    _PENDING_OPERATION = None
    return "Operación desconocida."
def _start_pending_integration(analysis: AnalysisResult | AnalysisBatch) -> str | None:
    """Solicita los parámetros obligatorios que falten en una integración."""
    global _PENDING_INTEGRATION
    results = analysis.results if isinstance(analysis, AnalysisBatch) else [analysis]
    for result in results:
        if result.intent != "integration" or not result.understood:
            continue
        entities = result.entities
        errors = entities.get("errors", [])
        if errors:
            return "No puedo preparar la integración:\n" + "\n".join(errors)
        missing = list(entities.get("missing_parameters", []))
        if not missing:
            continue
        action_name = entities.get("integration")
        definition = _INTEGRATIONS.get_definition(action_name)
        if definition is None:
            return "No hay metadatos para solicitar los parámetros de esa integración."
        _PENDING_INTEGRATION = {
            "action": action_name,
            "definition": definition,
            "parameters": dict(entities.get("parameters", {})),
            "missing": missing,
        }
        return _prompt_pending_integration()
    return None
def _prompt_pending_integration() -> str:
    pending = _PENDING_INTEGRATION
    parameter_name = pending["missing"][0]
    parameter = next(p for p in pending["definition"].parameters if p.name == parameter_name)
    return (f"Necesito el parámetro '{parameter.name}' ({parameter.type.__name__}): "
            f"{parameter.description}\nIntroduce su valor o escribe 'cancelar'.")
def _handle_pending_integration(value: str) -> str:
    """Recoge los parámetros ausentes y presenta el plan para confirmación."""
    global _PENDING_INTEGRATION, _PENDING_PLAN, _PENDING_ACTION_INDEX
    pending = _PENDING_INTEGRATION
    if value.strip().casefold() == "cancelar":
        _PENDING_INTEGRATION = None
        return "Solicitud de integración cancelada."
    if not value.strip():
        return "El valor no puede estar vacío.\n" + _prompt_pending_integration()
    parameter_name = pending["missing"][0]
    try:
        converted = _convert_parameter_value(pending["action"], parameter_name, value.strip())
    except (TypeError, ValueError) as error:
        return f"{error}\n{_prompt_pending_integration()}"
    pending["parameters"][parameter_name] = converted
    pending["missing"].pop(0)
    if pending["missing"]:
        return _prompt_pending_integration()
    plan = ActionPlan(
        actions=[Action(pending["action"], pending["parameters"])],
        requires_confirmation=True,
        reason="Parámetros obligatorios completados.",
    )
    _PENDING_INTEGRATION = None
    _PENDING_PLAN = plan
    _PENDING_ACTION_INDEX = 0
    return _format_action_plan(plan)
def _resolve_task_group(group: str) -> str:
    """Resuelve un grupo mediante su identificador o nombre."""
    groups = _BACKGROUND_TASKS.get_groups()
    for item in groups:
        if item.id == group or item.name.casefold() == group.casefold():
            return item.id
    raise KeyError(f"No existe el grupo '{group}'.")
def create_task_group(name: str, max_workers: int = 1) -> str:
    """Crea un grupo independiente de ejecución."""
    return _BACKGROUND_TASKS.create_group(name, max_workers)
def delete_task_group(group: str) -> bool:
    """Elimina un grupo que no tenga tareas pendientes o activas."""
    group_id = _resolve_task_group(group)
    return _BACKGROUND_TASKS.delete_group(group_id)
def configure_task_group(group: str, max_workers: int) -> bool:
    """Modifica la cantidad de trabajadores de un grupo inactivo."""
    group_id = _resolve_task_group(group)
    return _BACKGROUND_TASKS.configure_group(group_id, max_workers)
def list_task_groups() -> str:
    """Muestra los grupos disponibles y su capacidad."""
    groups = _BACKGROUND_TASKS.get_groups()
    if not groups:
        return "No hay grupos de ejecución."
    lines = ["Grupos de ejecución:"]
    for group in groups:
        lines.append(
            f"- {group.name} | ID: {group.id} | "
            f"Trabajadores: {group.max_workers} | "
            f"Pendientes: {group.pending_count} | "
            f"Ejecutándose: {group.running_count}"
        )
    return "\n".join(lines)
def list_group_tasks(group: str) -> str:
    """Muestra las tareas registradas en un grupo."""
    group_id = _resolve_task_group(group)
    tasks = _BACKGROUND_TASKS.get_group_tasks(group_id)
    if not tasks:
        return "Este grupo no tiene tareas registradas."
    lines = [f"Tareas del grupo '{group}':"]
    for task in tasks:
        lines.append(
            f"- {task.name} | ID: {task.id} | "
            f"Estado: {task.status.value}"
        )
    return "\n".join(lines)
def submit_background_task(
    function: Callable,
    *args,
    group: str = "default",
    name: str | None = None,
    **kwargs,
) -> str:
    """Asigna una función al grupo seleccionado."""
    group_id = _resolve_task_group(group)
    return _BACKGROUND_TASKS.submit_task(
        function,
        *args,
        name=name,
        group_id=group_id,
        **kwargs,
    )
def get_background_notifications():
    """Obtiene las notificaciones de tareas en segundo plano."""
    return _BACKGROUND_TASKS.get_notifications()
def shutdown_background_tasks() -> None:
    """Cierra los ejecutores de tareas en segundo plano."""
    _BACKGROUND_TASKS.shutdown()
def cancel_background_task(task_id: str) -> bool:
    """Cancela una tarea que todavía no ha comenzado."""
    return _BACKGROUND_TASKS.cancel_task(task_id)
def _handle_background_command(command: str) -> str | None:
    """Procesa los comandos directos de administración de grupos."""
    normalized = command.casefold()
    if normalized == "ver grupos":
        return list_task_groups()
    if normalized.startswith("crear grupo "):
        content = command[len("crear grupo "):].strip()
        workers = 1
        if " con " in content:
            name, configuration = content.rsplit(" con ", 1)
            parts = configuration.split()
            if len(parts) == 2 and parts[1].casefold() == "trabajadores":
                try:
                    workers = int(parts[0])
                except ValueError:
                    return "La cantidad de trabajadores debe ser un entero."
                content = name.strip()
        try:
            group_id = create_task_group(content, workers)
            return f"Grupo '{content}' creado. ID: {group_id}"
        except (TypeError, ValueError) as error:
            return str(error)
    if normalized.startswith("eliminar grupo "):
        group = command[len("eliminar grupo "):].strip()
        try:
            if delete_task_group(group):
                return f"Grupo '{group}' eliminado."
            return "No se puede eliminar el grupo porque tiene tareas activas."
        except (KeyError, ValueError) as error:
            return str(error)
    if normalized.startswith("configurar grupo "):
        content = command[len("configurar grupo "):].strip()
        parts = content.rsplit(" trabajadores ", 1)
        if len(parts) != 2:
            return "Usa: configurar grupo ID trabajadores CANTIDAD"
        group, workers_text = parts
        try:
            workers = int(workers_text.strip())
            if configure_task_group(group.strip(), workers):
                return "Cantidad de trabajadores actualizada."
            return "No se puede modificar un grupo con tareas pendientes o activas."
        except (KeyError, TypeError, ValueError) as error:
            return str(error)
    if normalized.startswith("ver tareas "):
        group = command[len("ver tareas "):].strip()
        try:
            return list_group_tasks(group)
        except KeyError as error:
            return str(error)
    if normalized.startswith("cancelar tarea "):
        task_id = command[len("cancelar tarea "):].strip()
        if cancel_background_task(task_id):
            return "Tarea cancelada."
        return "No se pudo cancelar. Puede que ya haya comenzado o no exista."
    return None
def _process_command(command: str) -> str:
    """Analiza, razona y procesa una instrucción recibida por JARVIS."""
    global _PENDING_PLAN, _PENDING_ACTION_INDEX
    global _PENDING_OPERATION, _PENDING_INTEGRATION
    if not isinstance(command, str):
        raise TypeError("La instrucción debe ser una cadena de texto.")
    command = command.strip()
    # Resolver primero la captura de parámetros de una integración.
    if _PENDING_INTEGRATION is not None:
        return _handle_pending_integration(command)
    # Resolver primero las operaciones pendientes.
    if _PENDING_GROUP_SELECTION is not None:
        return _handle_pending_group_selection(command)
    if _PENDING_OPERATION is not None:
        return _handle_plan_operation(command)
    # Resolver la autorización de un plan pendiente.
    if _PENDING_PLAN is not None:
        if command.casefold() in {"g", "guardar"}:
            _PENDING_OPERATION = {"type": "save_name"}
            return "¿Qué nombre deseas darle al plan?"
        return _handle_pending_confirmation(command)
    if not command:
        return "No he recibido ninguna instrucción."
    normalized = command.casefold()
    account_response = _handle_account_command(command)
    if account_response is not None:
        return account_response
    account_response = _switch_account(command)
    if account_response is not None:
        return account_response
    # Comandos de administración de tareas en segundo plano.
    background_response = _handle_background_command(command)
    if background_response is not None:
        return background_response
    # Comandos de gestión de planes guardados.
    if normalized == "ver planes":
        return _list_saved_plans()
    if normalized == "editar_plan" or normalized.startswith("editar_plan "):
        name = command[len("editar_plan"):].strip()
        return _begin_edit_plan(name)
    if normalized == "eliminar_plan" or normalized.startswith("eliminar_plan "):
        name = command[len("eliminar_plan"):].strip()
        return _begin_delete_plan(name)
    if normalized == "ejecutar_plan" or normalized.startswith("ejecutar_plan "):
        name = command[len("ejecutar_plan"):].strip()
        return _begin_execute_plan(name)
    if normalized.startswith("recuerda "):
        content = command[len("recuerda "):].strip()
        if not content:
            return "¿Qué información quieres que recuerde?"
        if ":" not in content:
            return (
                "Indica la información con este formato: "
                "recuerda clave: valor"
            )
        key, value = content.split(":", 1)
        if not key.strip() or not value.strip():
            return "La clave y el valor no pueden estar vacíos."
    if normalized.startswith("recupera "):
        key = command[len("recupera "):].strip()
        if not key:
            return "Indica qué información quieres recuperar."
    input_data = InputData(
        text=command,
        timestamp=datetime.now(timezone.utc),
        source="user",
    )
    try:
        analysis, plan = _AI_CORE.process_input(input_data)
        if not _has_understood_instruction(analysis):
            return "Todavía no tengo una función para realizar esa tarea."
        pending_response = _start_pending_integration(analysis)
        if pending_response is not None:
            return pending_response
        if not _requires_confirmation(analysis):
            plan.requires_confirmation = False
        if not plan.actions:
            return plan.reason or "No pude generar un plan de ejecución."
        if plan.requires_confirmation:
            _PENDING_PLAN = plan
            _PENDING_ACTION_INDEX = 0
            return _format_action_plan(plan)
        result = _AI_CORE.execute_plan(
            plan,
            confirmed=False,
        )
        if result.success:
            return result.output
        return result.error or "No pude completar la instrucción."
    except Exception:
        _PENDING_PLAN = None
        _PENDING_ACTION_INDEX = 0
        _PENDING_OPERATION = None
        return "Ha ocurrido un error al procesar la instrucción."
def process_command(command: str) -> str:
    """Procesa un mensaje y adjunta las notificaciones disponibles."""
    response = _process_command(command)
    return _append_notification_report(response)
def _format_action_plan(plan: ActionPlan) -> str:
    """Presenta las acciones y sus parámetros."""
    lines = [
        "He preparado el siguiente plan:",
        "",
        "PLAN DE EJECUCIÓN:",
    ]
    for index, action in enumerate(plan.actions, start=1):
        lines.append(f"{index}. {action.name}")
        for key, value in action.parameters.items():
            lines.append(f"   {key} = {value}")
    if plan.reason:
        lines.extend(("", f"Motivo: {plan.reason}"))
    lines.extend((
        "",
        "¿Cómo deseas continuar?",
        "S = Ejecutar solamente la siguiente acción",
        "O = Autorizar todas las acciones restantes",
        "N = Cancelar las acciones restantes",
        "G = Guardar este plan",
    ))
    return "\n".join(lines)
def _format_next_action(plan: ActionPlan, index: int) -> str:
    """Presenta la siguiente acción pendiente."""
    action = plan.actions[index]
    lines = [
        f"Siguiente acción ({index + 1}/{len(plan.actions)}):",
        f"Acción: {action.name}",
    ]
    for key, value in action.parameters.items():
        lines.append(f"   {key} = {value}")
    lines.extend((
        "",
        "S = Ejecutar esta acción",
        "O = Autorizar todas las acciones restantes",
        "N = Cancelar las acciones restantes",
        "G = Guardar este plan",
    ))
    return "\n".join(lines)
def _execute_pending_actions(
    start: int,
    all_remaining: bool,
) -> str:
    """Solicita el grupo para ejecutar las acciones autorizadas."""
    plan = _PENDING_PLAN
    if plan is None:
        return "No hay acciones pendientes de autorización."
    stop = len(plan.actions) if all_remaining else start + 1
    return _begin_group_selection(start, stop)
def _handle_pending_confirmation(command: str) -> str:
    """Procesa las respuestas de autorización del usuario."""
    global _PENDING_PLAN, _PENDING_ACTION_INDEX
    answer = command.strip().casefold()
    if answer in {"s", "si", "sí"}:
        return _execute_pending_actions(
            _PENDING_ACTION_INDEX,
            all_remaining=False,
        )
    if answer in {"o", "ok"}:
        return _execute_pending_actions(
            _PENDING_ACTION_INDEX,
            all_remaining=True,
        )
    if answer in {"n", "no"}:
        _PENDING_PLAN = None
        _PENDING_ACTION_INDEX = 0
        return "Plan cancelado. No se ejecutarán más acciones."
    return (
        "Respuesta no válida. Escribe S para ejecutar la siguiente acción, "
        "O para autorizar todas las restantes o N para cancelar."
    )