# Integraciones de JARVIS

## 1. Introducción

Las integraciones permiten ampliar las capacidades de JARVIS mediante módulos independientes. Cada integración incorpora funciones específicas sin necesidad de modificar el núcleo del sistema.

El objetivo es mantener una arquitectura modular en la que cada integración pueda desarrollarse, probarse, actualizarse y mantenerse de manera independiente.

Las integraciones se encuentran en:

```text
src/jarvis/ai/integrations/
```

JARVIS dispone de un sistema de descubrimiento automático mediante `IntegrationRegistry`, que detecta las integraciones organizadas en sus respectivos directorios.

---

## 2. Estructura de una integración

Cada integración debe tener su propio directorio y un archivo `__init__.py`.

Estructura conceptual:

```text
integrations/
│
├── calculadora/
│   ├── __init__.py
│   ├── calculator.py
│   └── tests.py
│
├── clima/
│   ├── __init__.py
│   ├── weather.py
│   └── tests.py
│
├── tiempo/
│   ├── __init__.py
│   ├── time_tools.py
│   └── tests.py
│
└── README.md
```

No todas las integraciones necesitan la misma cantidad de archivos. La organización debe responder a su complejidad.

| Archivo | Función |
|---|---|
| `__init__.py` | Punto de entrada y exposición de la integración. |
| Módulos Python | Implementación de sus funcionalidades. |
| `tests.py` | Pruebas automatizadas opcionales, pero recomendadas. |

`tests.py` es un archivo, no un directorio. Las integraciones sencillas pueden tener toda su implementación en un solo módulo, mientras que las más complejas pueden dividirse en varios.

---

## 3. Tutorial: crear una integración

### Paso 1. Crear el directorio

Dentro de `integrations/`, crea una carpeta con el nombre de la nueva integración.

Por ejemplo:

```text
integrations/
└── calculadora/
```

Utiliza nombres en minúsculas, sin espacios y que describan claramente su propósito.

### Paso 2. Crear los módulos

Crea los archivos necesarios para implementar las funcionalidades.

Por ejemplo:

```text
calculadora/
│
├── __init__.py
├── calculator.py
└── tests.py
```

`calculator.py` contendrá la lógica matemática, mientras que `__init__.py` permitirá exponer las funcionalidades de manera organizada.

### Paso 3. Programar `__init__.py`

Este archivo define las integraciones que JARVIS podrá descubrir y utilizar.

Para ello, se utilizan dos estructuras del núcleo:

- `IntegrationParameter`: define los parámetros que recibirá una integración.
- `IntegrationDefinition`: define la integración, sus características y la función que ejecutará.

Finalmente, todas las definiciones deben incluirse en una lista llamada `INTEGRATIONS`.

**Ejemplo:**

```python
from jarvis.ai.structures import IntegrationDefinition, IntegrationParameter
from .integration import calculate, calculate_ult

# Definición de parámetros
parametro_expresion = IntegrationParameter(
    name="expresion",
    description="Expresión que se va a calcular",
    type=str,
    flag="-x",
    required=True,
)

parametro_unidad = IntegrationParameter(
    name="unidad_angular",
    description="Unidad angular utilizada en la expresión",
    type=str,
    flag="-u",
    required=False,
)

# Primera definición de integración
calcular_integracion = IntegrationDefinition(
    name="calculadora",
    description="Recibe una expresión matemática y calcula su resultado",
    version="1.0.0",
    visible=False,
    parameters=[parametro_expresion, parametro_unidad],
    handler=calculate,
)

# Segunda definición de integración
mostrar_integracion = IntegrationDefinition(
    name="calcular",
    description="Calcula una expresión y devuelve el resultado en formato textual",
    version="1.0.0",
    visible=True,
    parameters=[parametro_expresion, parametro_unidad],
    handler=calculate_ult,
)

# Registro de las integraciones del paquete
INTEGRATIONS = [
    calcular_integracion,
    mostrar_integracion,
]
```

**Elementos que debes definir:**

| Elemento | Función |
|---|---|
| `IntegrationParameter` | Declara cada parámetro que puede recibir la integración. |
| `name` | Nombre del parámetro. |
| `description` | Explica qué información recibe. |
| `type` | Tipo de dato esperado. |
| `flag` | Bandera asociada al parámetro. |
| `required` | Indica si el parámetro es obligatorio. |
| `IntegrationDefinition` | Define una integración que JARVIS puede utilizar. |
| `name` | Nombre con el que se identifica la integración. |
| `description` | Describe su funcionalidad. |
| `version` | Versión de la integración. |
| `visible` | Determina si estará visible. |
| `parameters` | Lista de parámetros que recibe. |
| `handler` | Función que ejecutará la integración. |
| `INTEGRATIONS` | Lista que expone las definiciones del paquete. |

**Recomendaciones:**

- Importa las funciones desde los módulos donde implementaste la lógica.
- Utiliza una definición diferente para cada funcionalidad que quieras exponer.
- Puedes reutilizar parámetros cuando varias definiciones reciben los mismos datos.
- Mantén las funciones de ejecución fuera de `__init__.py`.
- No olvides incluir todas las definiciones en `INTEGRATIONS`.

`IntegrationRegistry` utiliza esta estructura para descubrir las integraciones disponibles. Por tanto, `INTEGRATIONS` es fundamental para que el paquete exponga correctamente sus funcionalidades.

### Paso 4. Implementar las funcionalidades

Desarrolla cada funcionalidad en el módulo correspondiente.

Procura que las funciones tengan responsabilidades claras, reciban parámetros definidos y devuelvan resultados previsibles.

Evita mezclar la lógica de la integración con el funcionamiento interno del núcleo de JARVIS.

### Paso 5. Aprovechar las herramientas internas

Antes de implementar un sistema de almacenamiento, memoria o procesamiento desde cero, comprueba si JARVIS ya proporciona una herramienta que puedas reutilizar.

Las integraciones deben aprovechar las capacidades existentes siempre que sea posible.

### Paso 6. Crear pruebas (opcional, recomendado)

Puedes crear un archivo `tests.py` para comprobar el funcionamiento de la integración.

Las pruebas no son obligatorias para crear una integración, pero son altamente recomendables, especialmente cuando se incorporan operaciones que modifican datos o interactúan con servicios externos.

Conviene comprobar:

- Funcionamiento correcto.
- Entradas inválidas.
- Casos límite.
- Errores esperados.
- Comportamiento cuando faltan datos o servicios externos.

Ejemplo de estructura:

```text
calculadora/
│
├── __init__.py
├── calculator.py
└── tests.py
```

### Paso 7. Comprobar la integración

Una vez implementada, verifica que:

1. `IntegrationRegistry` pueda descubrirla.
2. Sus funcionalidades estén expuestas correctamente.
3. Sus entradas sean validadas.
4. Sus errores no interrumpan el funcionamiento del núcleo.
5. Las pruebas disponibles sean satisfactorias.

---

## 4. Herramientas internas de JARVIS

Las integraciones no necesitan implementar por su cuenta todas las capacidades del asistente. Pueden apoyarse en los componentes internos de JARVIS.

### 4.1. DataTypeManager — Tipos de datos dinámicos

**Implementado.**

`DataTypeManager` permite crear estructuras de datos personalizadas y almacenar registros en tablas SQLite.

Cada tipo dinámico dispone de su propia tabla de almacenamiento.

Tipos de campos disponibles:

| Tipo | Uso |
|---|---|
| `text` | Cadenas de texto. |
| `integer` | Números enteros. |
| `real` | Números decimales. |
| `boolean` | Valores verdadero o falso. |
| `date` | Fechas. |
| `datetime` | Fechas y horas. |
| `json` | Estructuras de datos JSON. |

**Operaciones disponibles:**

Configuracion inicial para utilizar estas operaciones:

```python
from jarvis.datatypes import DataTypeManager
manager = DataTypeManager(integration="nombre_de_la_integracion")
```

| Método | Función | Llamada |
|---|---|---|
| `create_type()` | Crear un tipo de datos. | `manager.create_type()` |
| `get_type()` | Consultar la definición de un tipo. | `manager.get_type()` |
| `list_types()` | Listar los tipos existentes. | `manager.list_types()` |
| `edit_type()` | Modificar la estructura de un tipo. | `manager.edit_type()` |
| `delete_type()` | Eliminar un tipo y sus registros. | `manager.delete_type()` |
| `create_object()` | Crear un registro. | `manager.create_object()` |
| `get_object()` | Consultar un registro por identificador. | `manager.get_object()` |
| `get_objects()` | Consultar todos los registros. | `manager.get_objects()` |
| `edit_object()` | Modificar un registro. | `manager.edit_object()` |
| `delete_object()` | Eliminar un registro. | `manager.delete_object()` |


**Ejemplo conceptual:**

Una integración de cuentas podría crear un tipo llamado `Account`:

```python
{
    "service": "text",
    "username": "text",
    "created_at": "datetime"
}
```

Después podría utilizar `create_object()` para almacenar registros.

La integración debe encargarse de validar sus propias reglas de negocio y referencias entre registros.

**Recomendación: separar los datos persistentes**

Cuando una integración necesite conservar información entre sesiones, es recomendable crear un tipo dinámico propio mediante `DataTypeManager`.

Por ejemplo:

- La integración de cuentas puede utilizar un tipo `Account`.
- La integración de clima puede utilizar un tipo `WeatherHistory`.
- La integración de redes puede utilizar un tipo `NetworkConnection`.

Cada integracion puede utilizar los datos que sean necesarios, por ende se recomienda utilizar los tipos que sean necesarios para cada estructura que se deseé guardar.

Esto permite que cada integración mantenga sus datos en una tabla independiente, evitando mezclar su información con la memoria general de JARVIS.

También facilita modificar, consultar o eliminar los datos de una integración sin afectar los de las demás.

**Importante:** no almacenes contraseñas en texto plano. Los datos sensibles necesitan un mecanismo de protección adecuado. `DataTypeManager` proporciona almacenamiento estructurado, pero no debe considerarse por sí mismo un sistema de cifrado.

### 4.2. Memoria persistente

**Implementado.**

JARVIS dispone de almacenamiento persistente mediante SQLite.

Es importante distinguir entre:

- **Memoria general:** información persistente que pertenece al funcionamiento general del asistente.
- **Contexto conversacional:** información utilizada para relacionar entradas de una conversación.
- **Datos de integraciones:** información estructurada que pertenece a una funcionalidad específica.

**Recomendación:** si una integración necesita almacenar información propia a largo plazo, utiliza `DataTypeManager` para crear una tabla dinámica independiente.

De esta forma, la información de cada integración permanece separada del resto de la memoria de JARVIS y puede gestionarse mediante las operaciones disponibles de `DataTypeManager`.

### 4.3. Configuración

JARVIS dispone de configuración centralizada.

Las integraciones deben aprovecharla cuando necesiten rutas, parámetros o valores de configuración compartidos.

Las claves privadas, contraseñas y credenciales no deben escribirse directamente en el código fuente.

---

## 5. Integraciones planificadas

Las siguientes integraciones forman parte de la expansión prevista de JARVIS. Su descripción representa objetivos de desarrollo, no funcionalidades que necesariamente estén implementadas.

### 5.1. Calculadora

**Objetivo:** proporcionar capacidades matemáticas a JARVIS.

Funcionalidades previstas:

- Operaciones aritméticas.
- Operaciones con porcentajes.
- Potencias y raíces.
- Expresiones matemáticas.
- Operaciones con números decimales.
- Manejo de errores matemáticos.

La integración deberá validar las expresiones antes de evaluarlas y evitar la ejecución arbitraria de código.

### 5.2. Clima

**Objetivo:** permitir que JARVIS consulte información meteorológica.

Funcionalidades previstas:

- Consultar el clima actual.
- Consultar temperaturas.
- Consultar condiciones meteorológicas.
- Obtener pronósticos.
- Consultar información de distintas ubicaciones.

Esta integración dependerá de una fuente de información meteorológica y deberá gestionar errores de conexión y datos no disponibles.

### 5.3. Tiempo

**Objetivo:** incorporar herramientas para medir y controlar intervalos de tiempo.

Funcionalidades previstas:

- Crear cronómetros.
- Consultar el tiempo transcurrido.
- Crear temporizadores.
- Configurar la duración de los temporizadores.
- Notificar cuando un temporizador haya terminado.
- Gestionar varios temporizadores de manera independiente.

Esta integración estará enfocada exclusivamente en cronómetros y temporizadores. No se encargará de consultar fechas, horas ni zonas horarias.

### 5.4. Redes neuronales

**Objetivo:** proporcionar a JARVIS la capacidad de utilizar redes neuronales sencillas para realizar tareas de procesamiento y aprendizaje automático.

Funcionalidades previstas:

- Crear redes neuronales sencillas.
- Configurar sus capas y parámetros.
- Entrenar modelos con conjuntos de datos.
- Realizar predicciones.
- Evaluar resultados.
- Guardar y recuperar modelos entrenados.
- Permitir que otras integraciones utilicen las redes neuronales disponibles.

La integración buscará ofrecer una interfaz sencilla para trabajar con modelos neuronales sin necesidad de implementar toda la lógica matemática en cada integración.

Se priorizarán modelos pequeños y operaciones que puedan ejecutarse localmente.

---

## 6. Buenas prácticas de desarrollo

Todas las integraciones deben seguir estos principios:

### Independencia

Una integración debe poder mantenerse y actualizarse sin modificar innecesariamente otras integraciones.

### Modularidad

Divide las funcionalidades en módulos cuando sea necesario. Evita archivos excesivamente grandes.

### Validación

Comprueba los parámetros y los datos recibidos antes de procesarlos.

### Manejo de errores

Los errores de una integración deben gestionarse localmente y comunicarse de manera clara al núcleo.

### Seguridad

- No almacenar credenciales en texto plano.
- No ejecutar código arbitrario recibido como entrada.
- Validar las operaciones que afectan datos persistentes.
- Proteger la información sensible.
- Evitar exponer información privada en registros.

### Pruebas

Las pruebas automatizadas son opcionales, pero recomendadas. Cada funcionalidad importante debería contar con pruebas que permitan detectar errores antes de incorporarla al sistema.

### Reutilización

Antes de crear un sistema nuevo, comprueba si alguna herramienta interna de JARVIS puede resolver esa necesidad.

### Separación de datos

Cada integración debe mantener su información organizada y separada. Para datos persistentes propios, se recomienda utilizar tipos dinámicos mediante `DataTypeManager`.

---

## 7. Principio de arquitectura

Las integraciones son extensiones del núcleo de JARVIS, no sustitutos de este.

El núcleo proporciona las herramientas generales y las integraciones se concentran en ofrecer capacidades específicas.

Esta separación permite que JARVIS crezca sin convertirse en un sistema monolítico.

**Objetivo final:** construir un ecosistema de integraciones independientes que amplíen progresivamente las capacidades de JARVIS, manteniendo un núcleo estable, reutilizable y extensible.

**Recomendación: identificar los tipos por integración**

Para evitar conflictos cuando varias integraciones utilizan el mismo nombre de tipo, se recomienda que `DataTypeManager` identifique cada tipo mediante la combinación de cuenta, integración y nombre.

- Dos integraciones podrán utilizar nombres de tipo iguales sin compartir sus datos.
- Cada integración podrá renombrar sus propios tipos.
- Renombrar un tipo no deberá eliminar ni alterar sus registros.
- Una integración no podrá modificar ni eliminar tipos pertenecientes a otra.

## Recomendaciones

- Utiliza nombres claros para las integraciones. Los nombres de tipos de datos podrán repetirse entre integraciones cuando estén identificados por su propietario.
- Al crear una integracion que devuelva informacion, haga 2 versiones, una en formato texto para el usuario y una invisible en formato json o int