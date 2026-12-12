import re
import shlex
from collections.abc import Mapping
from .language import normalize_text
from .structures import AnalysisBatch, AnalysisResult, InputData, IntegrationDefinition
HELP_PHRASES = {"ayuda", "help", "necesito ayuda", "puedes ayudarme", "que puedes hacer", "qué puedes hacer"}
EXIT_PHRASES = {"salir", "exit", "quit", "cerrar jarvis", "apagar jarvis", "adios", "adiós"}
COMMAND_PATTERN = re.compile(r"\s+y\s+(?=recuerda\s+.+?:|recupera\s+|ejecuta\s+|ejecutar\s+)", re.IGNORECASE)
def _format_relevant_context(context, query: str) -> str:
    if not callable(getattr(context, "find_relevant", None)):
        raise TypeError("context debe proporcionar find_relevant().")
    relevant = context.find_relevant(query, limit=5, min_score=0.3)
    lines = []
    for data in relevant:
        source = data.source.lower()
        label = "Usuario" if source == "user" else "JARVIS" if source in ("assistant", "jarvis") else data.source.capitalize()
        lines.append(f"{label}: {data.text}")
    return "\n".join(lines)
def _convert_parameter(value: str, target_type: type):
    if target_type is bool:
        normalized = normalize_text(value)
        if normalized in {"true", "verdadero", "si", "1"}:
            return True
        if normalized in {"false", "falso", "no", "0"}:
            return False
        raise ValueError("Introduce un valor booleano válido.")
    try:
        return target_type(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"El valor '{value}' debe ser de tipo {target_type.__name__}.") from error
def _parse_integration_parameters(arguments: str, definition: IntegrationDefinition):
    try:
        tokens = shlex.split(arguments)
    except ValueError as error:
        return {}, [], [f"No pude interpretar los parámetros: {error}"]
    by_flag = {parameter.flag: parameter for parameter in definition.parameters}
    parameters, errors = {}, []
    index = 0
    while index < len(tokens):
        flag = tokens[index]
        index += 1
        parameter = by_flag.get(flag)
        if parameter is None:
            errors.append(f"Bandera desconocida: {flag}.")
            continue
        if parameter.name in parameters:
            errors.append(f"La bandera {flag} está repetida.")
            if index < len(tokens) and tokens[index] not in by_flag:
                index += 1
            continue
        if index >= len(tokens) or tokens[index] in by_flag:
            errors.append(f"Falta un valor para la bandera {flag}.")
            continue
        raw_value = tokens[index]
        index += 1
        try:
            parameters[parameter.name] = _convert_parameter(raw_value, parameter.type)
        except ValueError as error:
            errors.append(str(error))
    missing = [p.name for p in definition.parameters if p.required and p.name not in parameters]
    return parameters, missing, errors
def _analyze_account_command(text: str) -> AnalysisResult | None:
    patterns = [
        (
            "create_account",
            r"crear\s+cuenta(?:\s+(.+))?",
            ["name"],
        ),
        (
            "rename_account",
            r"renombrar\s+cuenta(?:\s+(\S+))?(?:\s+(.+))?",
            ["account_id", "name"],
        ),
        (
            "set_default_account",
            r"cuenta\s+predeterminada(?:\s+(\S+))?",
            ["account_id"],
        ),
        (
            "list_accounts",
            r"ver\s+cuentas",
            [],
        ),
    ]
    for integration, pattern, parameter_names in patterns:
        match = re.fullmatch(pattern, text.strip(), re.IGNORECASE)
        if not match:
            continue
        parameters = {}
        missing = []
        errors = []
        if integration == "create_account":
            name = match.group(1)
            if name:
                parameters["name"] = name.strip()
            else:
                missing.append("name")
        elif integration == "rename_account":
            account_id, name = match.groups()
            if not account_id:
                missing.append("account_id")
            else:
                try:
                    parameters["account_id"] = int(account_id)
                except ValueError:
                    errors.append("El ID de la cuenta debe ser un número.")
            if name:
                parameters["name"] = name.strip()
            else:
                missing.append("name")
        elif integration == "set_default_account":
            account_id = match.group(1)
            if not account_id:
                missing.append("account_id")
            else:
                try:
                    parameters["account_id"] = int(account_id)
                except ValueError:
                    errors.append("El ID de la cuenta debe ser un número.")
        return AnalysisResult(
            intent="integration",
            entities={
                "integration": integration,
                "parameters": parameters,
                "missing_parameters": missing,
                "errors": errors,
            },
            confidence=1.0,
            understood=True,
            capability_available=True
        )
    return None
def _analyze_single(
    data: InputData,
    context=None,
    available_integrations: Mapping[str, object] | None = None,
    integration_definitions: Mapping[str, IntegrationDefinition] | None = None,
) -> AnalysisResult:
    original_text = data.text.strip()
    normalized_text = normalize_text(original_text)
    if not normalized_text:
        return AnalysisResult(intent="unknown", understood=False)
    if normalized_text in HELP_PHRASES:
        return AnalysisResult(intent="help", confidence=1.0, understood=True, capability_available=True)
    if normalized_text in EXIT_PHRASES:
        return AnalysisResult(
            intent="exit",
            confidence=1.0,
            understood=True,
            capability_available=True,
        )
    if normalized_text in {
        "clear",
        "limpia la terminal",
        "limpiar la terminal",
        "limpia la pantalla",
        "limpiar pantalla",
    }:
        return AnalysisResult(
            intent="clear",
            confidence=1.0,
            understood=True,
            capability_available=True,
        )
    if normalized_text in {"see_integrations", "ver_integraciones"}:
        return AnalysisResult(
            intent="integration",
            entities={"integration": "see_integrations"},
            confidence=1.0,
            understood=True,
            capability_available=True,
        )
    account_result = _analyze_account_command(original_text)
    if account_result is not None:
        return account_result
    remember = re.fullmatch(r"recuerda\s+(.+?)\s*:\s*(.+)", original_text, re.IGNORECASE | re.DOTALL)
    if remember:
        return AnalysisResult(intent="remember", entities={"key": remember.group(1).strip(), "value": remember.group(2).strip()}, confidence=1.0, understood=True,capability_available=True)
    recall = re.fullmatch(r"recupera\s+(.+)", original_text, re.IGNORECASE | re.DOTALL)
    if recall and recall.group(1).strip():
        return AnalysisResult(
            intent="recall",
            entities={"key": recall.group(1).strip()},
            confidence=1.0,
            understood=True,
            capability_available=True,
        )
    match = re.fullmatch(
        r"(?:ejecuta|ejecutar|execute)\s+(\S+)(?:\s+(.*))?",
        original_text,
        re.IGNORECASE | re.DOTALL,
    )
    if match:
        requested_name = match.group(1)
        arguments = match.group(2) or ""
        if available_integrations is None:
            return AnalysisResult(
                intent="integration",
                entities={
                    "integration": requested_name,
                    "request": original_text,
                },
                confidence=1.0,
                understood=True,
                capability_available=None,
            )
        registered = {
            normalize_text(name.strip()): name
            for name in available_integrations
            if isinstance(name, str) and name.strip()
        }
        integration_name = registered.get(normalize_text(requested_name))
        if integration_name is None:
            return AnalysisResult(
                intent="integration",
                entities={
                    "integration": requested_name,
                    "request": original_text,
                },
                confidence=1.0,
                understood=True,
                capability_available=False,
            )
        definition = (
            integration_definitions.get(integration_name)
            if integration_definitions is not None
            else None
        )
        if definition is None:
            return AnalysisResult(
                intent="integration",
                entities={"integration": integration_name},
                confidence=1.0,
                understood=True,
                capability_available=True,
            )
        if not isinstance(definition, IntegrationDefinition):
            return AnalysisResult(
                intent="unknown",
                entities={"request": original_text},
                understood=False,
            )
        parameters, missing, errors = _parse_integration_parameters(
            arguments,
            definition,
        )
        return AnalysisResult(
            intent="integration",
            entities={
                "integration": integration_name,
                "parameters": parameters,
                "missing_parameters": missing,
                "errors": errors,
            },
            confidence=1.0,
            understood=True,
            capability_available=True,
        )
    # Las solicitudes que todavía no sabemos clasificar
    # se conservan para que el futuro modelo pueda analizarlas.
    entities = {"request": original_text}
    if context is not None:
        relevant_context = _format_relevant_context(
            context,
            original_text,
        )
        if relevant_context:
            entities["conversation_context"] = relevant_context
    return AnalysisResult(
        intent="unknown",
        entities=entities,
        confidence=0.0,
        understood=False,
        capability_available=None,
    )
def analyze_input(data: InputData, context=None, available_integrations: Mapping[str, object] | None = None, integration_definitions: Mapping[str, IntegrationDefinition] | None = None) -> AnalysisResult | AnalysisBatch:
    if not isinstance(data, InputData):
        raise TypeError("Se esperaba un objeto InputData.")
    if available_integrations is not None and not isinstance(available_integrations, Mapping):
        raise TypeError("available_integrations debe ser un Mapping.")
    if integration_definitions is not None and not isinstance(integration_definitions, Mapping):
        raise TypeError("integration_definitions debe ser un Mapping.")
    original_text = data.text.strip()
    if not original_text:
        return AnalysisResult(intent="unknown", understood=False)
    instructions = [part.strip() for part in COMMAND_PATTERN.split(original_text) if part.strip()]
    if len(instructions) == 1:
        return _analyze_single(data, context, available_integrations, integration_definitions)
    results = []
    for instruction in instructions:
        individual = InputData(text=instruction, timestamp=data.timestamp, source=data.source)
        results.append(_analyze_single(individual, context, available_integrations, integration_definitions))
    return AnalysisBatch(results=results)