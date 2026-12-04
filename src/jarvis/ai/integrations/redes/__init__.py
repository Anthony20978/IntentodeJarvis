from .integration import (
    _create_network,
    _create_train,
    _see_lists,
    _see_networks,
    _see_list,
    _see_network,
    __see_lists,
    __see_networks,  
    __see_list,
    __see_network,
    _add_to_list,
    _delete_from_list,
    _delete_list,
    _delete_network,
    _edit_network,
    _execute_network,
    __execute_network,
    _train_network,
    _train_network2
    )
from jarvis.ai.structures import IntegrationDefinition, IntegrationParameter
##Parametros de crear red
parametro_nombre = IntegrationParameter(
    name="nombre",
    description="Nombre de la red neuronal que se va a crear",
    type=str,
    flag="-n",
    required=True
    )
parametro_layers = IntegrationParameter(
    name="cantidad de capas",
    description="Cantidad de capas OCULTAS que la red tendrá",
    type=int,
    flag="-c",
    required=True
)
parametro_layers_sizes = IntegrationParameter(
    name="tamaño de las capas",
    description="el tamaño de las capas que tendrá la red.(Del formato [1,2,3])",
    type=str,
    flag="-t",
    required=True
)
parametro_enters = IntegrationParameter(
    name="entradas",
    description="cantidad de entradas que la red tendrá",
    type=int,
    flag="-e",
    required=True
)
parametro_results = IntegrationParameter(
    name="resultados",
    description="Cantidad de resultados que la red tendrá",
    type=int,
    flag="-r",
    required=True
)
parametro_activación = IntegrationParameter(
    name="activacion",
    description="Funcion de activacion que utilizará la red",
    type=str,
    flag="-a",
    required=False
    )
Crear_integracion = IntegrationDefinition(
    name="crear_red",
    description="Crear una red neuronal sencilla",
    version="0.1.0",
    parameters=[
        parametro_nombre,
        parametro_layers,
        parametro_layers_sizes,
        parametro_enters,
        parametro_results,
        parametro_activación],
    handler=_create_network,
    visible=True
)
parametro_nombre = IntegrationParameter(
    name="nombre",
    description="Nombre de la red neuronal que se va a editar",
    type=str,
    flag="-n",
    required=True
    )
parametro_layers = IntegrationParameter(
    name="cantidad de capas",
    description="Cantidad de capas OCULTAS que la red tendrá",
    type=int,
    flag="-c",
    required=False
)
parametro_layers_sizes = IntegrationParameter(
    name="tamaño de las capas",
    description="el tamaño de las capas que tendrá la red.(Del formato [1,2,3])",
    type=str,
    flag="-t",
    required=False
)
parametro_enters = IntegrationParameter(
    name="entradas",
    description="cantidad de entradas que la red tendrá",
    type=int,
    flag="-e",
    required=False
)
parametro_results = IntegrationParameter(
    name="resultados",
    description="Cantidad de resultados que la red tendrá",
    type=int,
    flag="-r",
    required=False
)
parametro_activación = IntegrationParameter(
    name="activacion",
    description="Funcion de activacion que utilizará la red",
    type=str,
    flag="-a",
    required=False
    )
editar_red_integracion = IntegrationDefinition(
    name="editar_red",
    description="editar una red",
    version="0.1.0",
    parameters=[
        parametro_nombre,
        parametro_layers,
        parametro_layers_sizes,
        parametro_enters,
        parametro_results,
        parametro_activación],
    handler=_edit_network,
    visible=True
)
## crear entrenamiento
parametro_nombre= IntegrationParameter(
    name="nombre",
    description="nombre de la lista que se usara para entrenar",
    type=str,
    flag="-n",
    required=True
)
parametro_entradas = IntegrationParameter(
    name="entradas",
    description="Las entradas que se proporcionaran a la red. En formato [[1,2,3],[1,2,3]], donde cada array dentro del principal representa una prueba y cada valor dentro de una prueba representa un valor para una neurona diferente (si faltan se asignará 0).",
    type=str,
    flag="-e",
    required=True
)
parametro_resultados = IntegrationParameter(
    name="resultados",
    description="Los resultados que se esperan de la red. En formato [[1,2,3],[1,2,3]], donde cada array dentro del principal representa una prueba y cada valor dentro de una prueba representa un valor para una neurona diferente.",
    type=str,
    flag="-r",
    required=True
)
Crear_entrenamiento_integracion = IntegrationDefinition(
    name="crear_entrenamiento",
    description="Crea una lista de datos que se usa para entrenar una red",
    version="0.1.0",
    parameters=[
        parametro_nombre,
        parametro_entradas,
        parametro_resultados
    ],
    handler= _create_train,
    visible=True
)
Ver_redes_integracion = IntegrationDefinition(
    name="ver_redes",
    description="muestra las redes creadas",
    version="0.1.0",
    parameters=[],
    handler= _see_networks,
    visible=True
)
ver_listas_integracion = IntegrationDefinition(
    name="ver_entrenamientos",
    description="Muestra todas las listas de entrenamientos registradas",
    version="0.1.0",
    parameters=[],
    handler= _see_lists,
    visible=True
)
_Ver_redes_integracion = IntegrationDefinition(
    name="_ver_redes_",
    description="muestra las redes creadas",
    version="0.1.0",
    parameters=[],
    handler= __see_networks,
    visible=False
)
_ver_listas_integracion = IntegrationDefinition(
    name="_ver_entrenamientos_",
    description="Muestra todas las listas de entrenamientos registradas",
    version="0.1.0",
    parameters=[],
    handler= __see_lists,
    visible=False
)
nombre = IntegrationParameter(
    name="nombre",
    description="Cual red o entrenamiento de desea ver.",
    type=str,
    flag="-n",
    required=True
)
Ver_red_integracion = IntegrationDefinition(
    name="ver_red",
    description="muestra los datos de una red",
    version="0.1.0",
    parameters=[nombre],
    handler= _see_network,
    visible=True
)
ver_lista_integracion = IntegrationDefinition(
    name="ver_entrenamiento",
    description="Muestra una lista de entrenamiento registrada",
    version="0.1.0",
    parameters=[nombre],
    handler= _see_list,
    visible=True
)
_Ver_red_integracion = IntegrationDefinition(
    name="_ver_red_",
    description="muestra los datos de una red",
    version="0.1.0",
    parameters=[nombre],
    handler= __see_network,
    visible=False
)
_ver_lista_integracion = IntegrationDefinition(
    name="_ver_entrenamiento_",
    description="Muestra una lista de entrenamiento registrada",
    version="0.1.0",
    parameters=[nombre],
    handler= __see_list,
    visible=False
)
agregar_alista_integracion = IntegrationDefinition(
    name="agregar_a_lista",
    description="Agrega pruebas a una lista de entrenamiento.",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="A cual red se le van a agregar pruebas.",
            type=str,
            flag="-n",
            required=True
        ),
        IntegrationParameter(
            name="entradas",
            description="Entradas de las pruebas que se van a agregar (formato [[1,2,3],[4,5,6]]).",
            type=str,
            flag="-e",
            required=True
        ),
        IntegrationParameter(
            name="resultados",
            description="Resultados esperados de las nuevas pruebas (formato [[1,2,3],[4,5,6]]).",
            type=str,
            flag="-r",
            required=True
        )
    ],
    handler= _add_to_list,
    visible=True
)
eliminar_de_lista_integracion = IntegrationDefinition(
    name="eliminar_de_lista",
    description="elimina pruebas de una lista de entrenamiento.",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="A cual red se le van a eliminar pruebas.",
            type=str,
            flag="-n",
            required=True
        ),
        IntegrationParameter(
            name="entradas",
            description="Entradas de las pruebas que se van a eliminar (formato [[1,2,3],[4,5,6]]).",
            type=str,
            flag="-e",
            required=True
        )
    ],
    handler= _delete_from_list,
    visible=True
)
eliminar_lista_integracion = IntegrationDefinition(
    name="eliminar_lista",
    description="elimina una lista de entrenamiento.",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="Lista a eliminar.",
            type=str,
            flag="-n",
            required=True
        )
    ],
    handler= _delete_list,
    visible=True
)
eliminar_red_integracion = IntegrationDefinition(
    name="eliminar_red",
    description="elimina una red de entrenamiento.",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="Red a eliminar.",
            type=str,
            flag="-n",
            required=True
        )
    ],
    handler= _delete_network,
    visible=True
)
executar_red_integracion=IntegrationDefinition(
    name="ejecutar_red",
    description="Executa una red neuronal existente",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="Nombre de la red a executar",
            type=str,
            flag="-n",
            required=True
        ),
        IntegrationParameter(
            name="entradas",
            description="Entradas a introducir en la red. Del formato [1,2,3]",
            type=str,
            flag="-e",
            required=True
        )
    ],
    handler=_execute_network,
    visible=True
)
_executar_red_integracion=IntegrationDefinition(
    name="_ejecutar_red_",
    description="Executa una red neuronal existente y devuelve un json con los resultados",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre",
            description="Nombre de la red a executar",
            type=str,
            flag="-n",
            required=True
        ),
        IntegrationParameter(
            name="entradas",
            description="Entradas a introducir en la red. Del formato [1,2,3]",
            type=str,
            flag="-e",
            required=True
        )
    ],
    handler=__execute_network,
    visible=False
)
entrenar = IntegrationDefinition(
    name="entrenar_red",
    description="Entrena una red utilizando una lista de entrenamiento. Tanto la red como la lista deben ser creadas anteriormente",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre de la red",
            description="Nombre de la red que se va a entrenar",
            type=str,
            flag="-r",
            required=True
        ),
        IntegrationParameter(
            name="nombre de la lista",
            description="Nombre de la lista que se va a utilizar",
            type=str,
            flag="-l",
            required=True
        ),
        IntegrationParameter(
            name="aprendizaje",
            description="Constante de aprendizaje utilizada en el entrenamiento",
            type=float,
            flag="-a",
            required=False
        ),
        IntegrationParameter(
            name="epocas",
            description="Cantidad de veces que la red pasará por entrenamiento",
            type=int,
            flag="-t",
            required=False
        )
    ],
    handler=_train_network,
    visible=True
)
entrenar2 = IntegrationDefinition(
    name="entrenar_red_progresivamente",
    description="Entrena una red utilizando una lista de entrenamiento. Tanto la red como la lista deben ser creadas anteriormente. sta version pasa la red por varias constantes de aprendizaje de mayor a menor de manera que la red aprende rapido en un inicio y corrigue los pequeños detalles",
    version="0.1.0",
    parameters=[
        IntegrationParameter(
            name="nombre de la red",
            description="Nombre de la red que se va a entrenar",
            type=str,
            flag="-r",
            required=True
        ),
        IntegrationParameter(
            name="nombre de la lista",
            description="Nombre de la lista que se va a utilizar",
            type=str,
            flag="-l",
            required=True
        ),
        IntegrationParameter(
            name="epocas",
            description="Cantidad de veces que la red pasará por entrenamiento",
            type=int,
            flag="-t",
            required=False
        )
    ],
    handler=_train_network2,
    visible=True
)
INTEGRATIONS = [
    Crear_integracion,
    Crear_entrenamiento_integracion,
    Ver_redes_integracion,
    ver_listas_integracion,
    Ver_red_integracion,
    ver_lista_integracion,
    _Ver_redes_integracion,
    _ver_listas_integracion,
    _Ver_red_integracion,
    _ver_lista_integracion,
    agregar_alista_integracion,
    eliminar_de_lista_integracion,
    eliminar_lista_integracion,
    eliminar_red_integracion,
    editar_red_integracion,
    executar_red_integracion,
    _executar_red_integracion,
    entrenar,
    entrenar2
    ]