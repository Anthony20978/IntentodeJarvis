import ast
import json
from .dev import neural_integration
def _create_network(parameters: dict) -> str:
    name = parameters["nombre"]
    activation = parameters.get("activacion","none")
    layers = parameters["cantidad de capas"]
    enters = parameters["entradas"]
    results = parameters["resultados"]
    try:
        layers_sizes = ast.literal_eval(parameters["tamaño de las capas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"layers_sizes inválido: {e}") from e
    with neural_integration() as nn:
        nn.create_network(name=name, activation=activation, layers=layers, layers_sizes=layers_sizes, enters=enters, results=results)
    return "Se a creado la red exitosamente"
def _create_train(parameters:dict) -> str:
    name = parameters["nombre"]
    try:
        results = ast.literal_eval(parameters["resultados"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"resultados inválido: {e}") from e
    try:
        enters = ast.literal_eval(parameters["entradas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"entradas inválido: {e}") from e
    with neural_integration() as nn:
        nn.create_training_list(name=name, results=results,enters=enters)
    return "Se a creado la lista exitosamente"
def _see_lists(parameters:dict)->str:
    with neural_integration() as nn:
        lines = ["Listas de entrenamiento encontradas:\n"]
        lss = nn.manager.get_objects("Entrenamientos",integration="Redes")
        for i,list in enumerate(lss,start=1):
            lines.append(f"{i}. Nombre:{list["name"]}\n")
            ent = json.loads(list["enters"])
            res = json.loads(list["results"])
            if len(ent)!=len(res):
                lines.append("La lista tiene una diferente cantidad de entradas y resultados esperados.\n")
            else:
                for i in range(len(ent)):
                    lines.append(f"Prueba numero {i+1}: \n")
                    entradas=ent[i]
                    salidas=res[i]
                    lines.append(f"Entradas:{str(entradas)}\n")
                    lines.append(f"Salidas:{str(salidas)}\n")
        return "".join(lines)
def _see_networks(parameters:dict)->str:
    with neural_integration() as nn:
        lss = nn.manager.get_objects("Redes_neuronales_simples",integration="Redes")
        lines =["Redes neuronales encontradas:\n"]
        for i,list in enumerate(lss,start=1):
            lines.append(f"{i}. Nombre: {list["name"]}\n")
            lines.append(f"Activación: {list["activation"]}\n")
            lines.append[f"Expresion lambda {list["lambda"]}"]
            lines.append(f"Cantidad de entradas: {list["enters"]}\n")
            lines.append(f"Cantidad de resultados: {list["results"]}\n")
            lines.append(f"Cantidad de capas ocultas: {list["layers"]}\n")
            lines.append(f"Tamaños de las capas:\n")
            for j,capa in enumerate(list["layers_sizes"],start=1):
                lines.append(f"Capa oculta #{j}: {capa} neuronas") 
        return "".join(lines)
def _see_list(parameters:dict)->str:
    _nombre = parameters["nombre"]
    with neural_integration() as nn:
        lines = ["Listas de entrenamiento encontradas:\n"]
        list = nn.manager.get_object(type_name="Entrenamientos",identifier=_nombre, integration="Redes")
        lines.append(f"Nombre:{list["name"]}\n")
        ent = json.loads(list["enters"])
        res = json.loads(list["results"])
        if len(ent)!=len(res):
            lines.append("La lista tiene una diferente cantidad de entradas y resultados esperados.\n")
        else:
            for i in range(len(ent)):
                entradas=ent[i]
                salidas = res[i]
                lines.append(f"Entradas:{str(entradas)}\n")
                lines.append(f"Salidas:{str(salidas)}\n")
        return "".join(lines)
def _see_network(parameters:dict)->str:
    _nombre=parameters["nombre"]
    with neural_integration() as nn:
        lss = nn.manager.get_object(type_name="Redes_neuronales_simples",identifier=_nombre,integration="Redes")
        lines =["Redes neuronales encontradas:\n"]
        for i,list in enumerate(lss,start=1):
            lines.append(f"{i}. Nombre:{list["name"]}\n")
            lines.append(f"Activación: {list["activation"]}\n")
            lines.append(f"Expresion lambda: {list["lambda"]}")
            lines.append(f"Cantidad de entradas: {list["enters"]}\n")
            lines.append(f"Cantidad de resultados: {list["results"]}\n")
            lines.append(f"Cantidad de capas ocultas: {list["layers"]}\n")
            lines.append(f"Tamaños de las capas:\n")
            for j,capa in enumerate(list["layers_sizes"],start=1):
                lines.append(f"Capa oculta #{j}: {capa} neuronas") 
        return "".join(lines)
def __see_list(parameters:dict)->str:
    _nombre = parameters["nombre"]
    with neural_integration() as nn:
        lss = nn.manager.get_object(type_name="Entrenamientos",identifier=_nombre,integration="Redes")
        return json.dumps(lss)
def __see_network(parameters:dict)->str:
    _nombre=parameters["nombre"]
    with neural_integration() as nn:
        lss = nn.manager.get_object(type_name="Redes_neuronales_simples",identifier=_nombre,integration="Redes")
        return json.dumps(lss)
def __see_lists(parameters:dict)->str:
    with neural_integration() as nn:
        lss = nn.manager.get_objects("Entrenamientos",integration="Redes")
        return json.dumps(lss)
def __see_networks(parameters:dict)->str:
    with neural_integration() as nn:
        lss = nn.manager.get_objects("Redes_neuronales_simples",integration="Redes")
        return json.dumps(lss)
def _add_to_list(parameters:dict)->str:
    try:
        results = ast.literal_eval(parameters["resultados"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"resultados inválido: {e}") from e
    try:
        enters = ast.literal_eval(parameters["entradas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"entradas inválido: {e}") from e
    nombre = parameters["nombre"]
    with neural_integration() as nn:
        return nn.add_to_training_list(name=nombre,enters=enters,results=results)
def _delete_from_list(parameters:dict)->str:
    try:
        enters = ast.literal_eval(parameters["entradas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"entradas inválido: {e}") from e
    nombre = parameters["nombre"]
    with neural_integration() as nn:
        nn.delete_from_training_list(name=nombre,enters=enters)
        return "Lista eliminada correctamente" 
def _delete_list(parameters:dict)->str:
    name = parameters["nombre"]
    with neural_integration() as nn:
        nn.delete_training_list(name=name)
        return "Prueba eliminada correctamente"
def _delete_network(parameters:dict)->str:
    name = parameters["nombre"]
    with neural_integration() as nn:
        return nn.delete_network(name=name)
def _edit_network(parameters: dict) -> str:
        name = parameters["nombre"]
        activation = parameters.get("activacion")
        layers = parameters.get("cantidad de capas")
        enters = parameters.get("entradas")
        results = parameters.get("resultados")
        if layers is not None:
            layers = int(layers)
        if enters is not None:
            enters = int(enters)
        if results is not None:
            results = int(results)
        layers_sizes = parameters.get("tamaño de las capas")
        if layers_sizes is not None:
            try:
                layers_sizes = ast.literal_eval(layers_sizes)
            except (ValueError, SyntaxError) as e:
                raise ValueError(f"layers_sizes inválido: {e}") from e
        with neural_integration() as nn:
            nn.edit_network(
                name=name,
                activation=activation,
                layers=layers,
                layers_sizes=layers_sizes,
                enters=enters,
                results=results
            )
        return "Se ha editado la red exitosamente"
def _execute_network(parameters:dict)->str:
    name=parameters["nombre"]
    try:
        enters = ast.literal_eval(parameters["entradas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"entradas inválido: {e}") from e
    with neural_integration() as nn:
        result= nn.execute_network(name,enters)
    return f"El resultado de ejecutar {name} con entradas {str(enters)} es {str(result)}"
def __execute_network(parameters:dict)->str:
    name=parameters["nombre"]
    try:
        enters = ast.literal_eval(parameters["entradas"])
    except (KeyError, ValueError, SyntaxError) as e:
        raise ValueError(f"entradas inválido: {e}") from e
    with neural_integration() as nn:
        result= nn.execute_network(name,enters)
    rs={
        "nombre":name,
        "entradas":enters,
        "resultado":result
    }
    return json.dumps(rs)
def _train_network(parameters:dict)->str:
    red = parameters["nombre de la red"]
    entrenamiento = parameters["nombre de la lista"]
    css = parameters.get("aprendizaje",0.5)
    epoca = parameters.get("epocas",10000)
    with neural_integration() as nn:
        return nn.train_network(red, entrenamiento,css, epoca)
def _train_network2(parameters:dict)->str:
    red = parameters["nombre de la red"]
    entrenamiento = parameters["nombre de la lista"]
    epoca = parameters.get("epocas",10000)
    with neural_integration() as nn:
        for css in [0.6,0.5,0.4,0.2,0.1,0.01,0.001,0.00001]:
            return nn.train_network(red, entrenamiento,css, epoca)