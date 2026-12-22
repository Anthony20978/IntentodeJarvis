from jarvis.ai.tensor import Tensor
import math
from datetime import datetime, timezone
from jarvis.datatypes import DataTypeManager
TYPE_NAME = "transformer_checkpoints"
FORMAT_VERSION = 2
FIELDS = {
    "name": "text",
    "architecture": "json",
    "parameters": "json",
    "optimizer_state": "json",
    "epoch": "integer",
    "history": "json",
    "format_version": "integer",
    "created_at": "datetime",
    "updated_at": "datetime",
}
def _validate_name(name):
    if not isinstance(name, str):
        raise TypeError("name debe ser una cadena.")
    if not name.strip():
        raise ValueError("name no puede estar vacío.")
    return name.strip()
def _flatten_values(values):
    if hasattr(values, "tolist"):
        values = values.tolist()
    if isinstance(values, (list, tuple)):
        result = []
        for value in values:
            result.extend(_flatten_values(value))
        return result
    return [values]
def _tensor_state(tensor, name):
    if tensor is None:
        return None
    if not hasattr(tensor, "data") or not hasattr(tensor, "shape"):
        raise TypeError(f"El estado '{name}' no es un Tensor válido.")
    values = _flatten_values(tensor.to_list() if callable(getattr(tensor, "to_list", None)) else tensor.data)
    if len(values) != math.prod(tensor.shape):
        raise ValueError(f"El estado '{name}' tiene una forma inválida.")
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"El estado '{name}' contiene valores inválidos.")
    return {"shape": list(tensor.shape), "data": [float(value) for value in values]}
def _get_parameters(model):
    method = getattr(model, "named_parameters", None)
    if not callable(method):
        raise TypeError("model debe implementar named_parameters().")
    parameters = method()
    if not isinstance(parameters, dict) or not parameters:
        raise ValueError("El modelo no contiene parámetros entrenables.")
    result = {}
    for name, parameter in parameters.items():
        if not isinstance(name, str) or not name:
            raise ValueError("El nombre de un parámetro no es válido.")
        state = _tensor_state(parameter, name)
        if state is None:
            raise TypeError(f"El parámetro '{name}' no es válido.")
        result[name] = state
    return result
def _get_architecture(model, parameters):
    blocks = getattr(model, "blocks", None)
    if not isinstance(blocks, (list, tuple)) or not blocks:
        raise TypeError("El modelo debe tener una colección de bloques Transformer.")
    try:
        architecture = {
            "vocab_size": model.vocab_size,
            "embedding_dim": model.embedding_dim,
            "max_length": model.max_length,
            "num_layers": len(blocks),
            "num_heads": blocks[0].attention.num_heads,
            "hidden_dim": blocks[0].feed_forward.first.output_size,
            "parameter_shapes": {
                name: value["shape"] for name, value in parameters.items()
            },
        }
    except AttributeError as exc:
        raise TypeError("No se pudo obtener la arquitectura del Transformer.") from exc
    return architecture
def _get_optimizer_state(trainer):
    if trainer is None:
        return {}
    if not isinstance(getattr(trainer, "optimizers", None), dict):
        raise TypeError("trainer debe contener un diccionario de optimizadores.")
    result = {}
    for name, optimizer in trainer.optimizers.items():
        state = {
            "class": type(optimizer).__name__,
            "config": {},
            "tensors": {},
            "step_count": getattr(optimizer, "step_count", None),
        }
        for attribute in ("learning_rate", "momentum", "beta1", "beta2", "epsilon"):
            if hasattr(optimizer, attribute):
                state["config"][attribute] = getattr(optimizer, attribute)
        for attribute in ("velocity", "first_moment", "second_moment"):
            value = getattr(optimizer, attribute, None)
            state["tensors"][attribute] = _tensor_state(value, f"{name}.{attribute}")
        result[name] = state
    return result
def _validate_optimizer_state(trainer, saved_states):
    if trainer is None:
        return {}
    if not isinstance(saved_states, dict):
        raise ValueError("El estado de los optimizadores no es válido.")
    if set(saved_states) != set(trainer.optimizers):
        raise ValueError("Los optimizadores no coinciden con el checkpoint.")
    restored = {}
    for name, optimizer in trainer.optimizers.items():
        saved = saved_states[name]
        if not isinstance(saved, dict):
            raise ValueError(f"Estado inválido para el optimizador '{name}'.")
        if saved.get("class") != type(optimizer).__name__:
            raise ValueError(f"El tipo del optimizador '{name}' no coincide.")
        config = saved.get("config")
        if not isinstance(config, dict):
            raise ValueError(f"Configuración inválida para '{name}'.")
        for attribute, value in config.items():
            current = getattr(optimizer, attribute, None)
            if current != value:
                raise ValueError(f"La configuración de '{name}' no coincide.")
        tensors = saved.get("tensors")
        if not isinstance(tensors, dict):
            raise ValueError(f"Estado tensorial inválido para '{name}'.")
        parameter = trainer.model.named_parameters()[name]
        tensor_values = {}
        for attribute in ("velocity", "first_moment", "second_moment"):
            state = tensors.get(attribute)
            if state is None:
                tensor_values[attribute] = None
                continue
            if not isinstance(state, dict) or state.get("shape") != list(parameter.shape):
                raise ValueError(f"La forma de '{name}.{attribute}' no coincide.")
            values = state.get("data")
            if not isinstance(values, list) or len(values) != math.prod(parameter.shape):
                raise ValueError(f"Datos inválidos en '{name}.{attribute}'.")
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
                raise ValueError(f"Valores inválidos en '{name}.{attribute}'.")
            tensor_values[attribute] = list(values)
        step_count = saved.get("step_count")
        if step_count is not None and (isinstance(step_count, bool) or not isinstance(step_count, int) or step_count < 0):
            raise ValueError(f"Contador de pasos inválido para '{name}'.")
        restored[name] = {"tensors": tensor_values, "step_count": step_count}
    return restored
def _ensure_type(manager, create=True):
    metadata = manager.get_type(TYPE_NAME)
    if metadata is None:
        if not create:
            raise ValueError("No existe el tipo de checkpoints en esta cuenta.")
        metadata = manager.create_type(
            name=TYPE_NAME,
            fields=FIELDS,
            identifier="name",
        )
    if metadata["fields"] != FIELDS:
        raise ValueError("La estructura del tipo de checkpoints no coincide.")
    return metadata
def save_checkpoint(model, name, trainer=None, epoch=0, history=None):
    """Guarda el modelo y, opcionalmente, el estado completo del entrenamiento."""
    name = _validate_name(name)
    if trainer is not None and getattr(trainer, "model", None) is not model:
        raise ValueError("El trainer debe pertenecer al modelo indicado.")
    if isinstance(epoch, bool) or not isinstance(epoch, int) or epoch < 0:
        raise ValueError("epoch debe ser un entero mayor o igual a cero.")
    if history is None:
        history = [] if trainer is None else list(trainer.history)
    if not isinstance(history, list):
        raise TypeError("history debe ser una lista.")
    parameters = _get_parameters(model)
    architecture = _get_architecture(model, parameters)
    optimizer_state = _get_optimizer_state(trainer)
    now = datetime.now(timezone.utc).isoformat()
    with DataTypeManager() as manager:
        _ensure_type(manager)
        existing = manager.get_object(TYPE_NAME, name)
        data = {
            "architecture": architecture,
            "parameters": parameters,
            "optimizer_state": optimizer_state,
            "epoch": epoch,
            "history": history,
            "format_version": FORMAT_VERSION,
            "updated_at": now,
        }
        if existing is None:
            data["name"] = name
            data["created_at"] = now
            manager.create_object(TYPE_NAME, data)
        else:
            manager.edit_object(TYPE_NAME, name, data)
    return name
def load_checkpoint(model, name, trainer=None):
    """Restaura el modelo y, opcionalmente, el estado del entrenamiento."""
    name = _validate_name(name)
    if trainer is not None and getattr(trainer, "model", None) is not model:
        raise ValueError("El trainer debe pertenecer al modelo indicado.")
    with DataTypeManager() as manager:
        _ensure_type(manager, create=False)
        checkpoint = manager.get_object(TYPE_NAME, name)
    if checkpoint is None:
        raise ValueError(f"No existe el checkpoint '{name}'.")
    if checkpoint.get("format_version") != FORMAT_VERSION:
        raise ValueError("Versión de checkpoint no compatible.")
    current_parameters = _get_parameters(model)
    current_architecture = _get_architecture(model, current_parameters)
    if checkpoint.get("architecture") != current_architecture:
        raise ValueError("La arquitectura del modelo no coincide con el checkpoint.")
    saved_parameters = checkpoint.get("parameters")
    if not isinstance(saved_parameters, dict) or set(saved_parameters) != set(current_parameters):
        raise ValueError("Los parámetros guardados no coinciden con el modelo.")
    restored_parameters = {}
    for name, parameter in model.named_parameters().items():
        saved = saved_parameters[name]
        if not isinstance(saved, dict) or saved.get("shape") != list(parameter.shape):
            raise ValueError(f"La forma del parámetro '{name}' no coincide.")
        values = saved.get("data")
        if not isinstance(values, list) or len(values) != math.prod(parameter.shape):
            raise ValueError(f"Datos inválidos para el parámetro '{name}'.")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
            raise ValueError(f"Valores inválidos para el parámetro '{name}'.")
        restored_parameters[name] = list(values)
    restored_optimizers = _validate_optimizer_state(
        trainer,
        checkpoint.get("optimizer_state", {}),
    )
    for name, parameter in model.named_parameters().items():
        parameter.data = Tensor(restored_parameters[name], shape=parameter.shape).data
    if trainer is not None:
        for name, optimizer in trainer.optimizers.items():
            state = restored_optimizers[name]
            for attribute, values in state["tensors"].items():
                if values is None:
                    setattr(optimizer, attribute, None)
                else:
                    parameter = model.named_parameters()[name]
                    setattr(optimizer, attribute, Tensor(values, shape=parameter.shape))
            if state["step_count"] is not None:
                optimizer.step_count = state["step_count"]
        trainer.history = list(checkpoint.get("history", []))
        trainer.start_epoch = checkpoint.get("epoch", 0)
    return model