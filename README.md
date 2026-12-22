# JARVIS

## Propósito

JARVIS es un proyecto de asistente personal desarrollado principalmente en Python. Su objetivo es construir progresivamente una inteligencia artificial propia, capaz de comprender instrucciones, analizar información, aprender y ejecutar tareas mediante sus capacidades internas.

Entre sus objetivos se encuentran:
- Mantener conversaciones y comprender instrucciones en lenguaje natural.
- Analizar información y desarrollar mecanismos propios de razonamiento.
- Crear, entrenar, administrar y ejecutar redes neuronales.
- Programar e incorporar nuevas herramientas mediante instrucciones de lenguaje natural, con confirmación cuando sea necesaria.
- Gestionar diferentes modelos y redes neuronales.
- Ampliar sus capacidades mediante integraciones modulares.
- Adaptar su funcionamiento al hardware disponible.

JARVIS busca mantener su independencia de servicios externos, permitiendo utilizarlos opcionalmente cuando aporten beneficios.

## Instalación

Desde la raíz del proyecto, ejecuta:

```powershell
python -m pip install -e .
```

## Versión

`v0.3.8`

## Estado del proyecto

JARVIS se encuentra actualmente en la **Fase 3: Cerebro e inteligencia**.

El proyecto dispone de:
- Núcleo inicial y procesamiento de comandos.
- Memoria persistente mediante SQLite.
- Arquitectura modular de integraciones.
- Sistema de planificación y ejecución de acciones.
- Componentes propios para procesamiento del lenguaje.
- Motor neuronal con operaciones, capas, inferencia y entrenamiento.
- Arquitectura Transformer experimental.
- Sistema de detección y selección de dispositivos de procesamiento.
- Sistema de checkpoints para conservar y recuperar modelos entrenados.

La inteligencia conversacional todavía está en desarrollo. Los modelos neuronales actuales son experimentales y requieren mejoras en comprensión, razonamiento, memoria contextual y generación de respuestas.

Actualmente se trabaja en optimizar el procesamiento mediante GPU, reducir las transferencias entre CPU y GPU y mejorar la compatibilidad con diferentes dispositivos.

También se está desarrollando el reconocimiento de múltiples acciones dentro de una misma instrucción.

## Integraciones

Las integraciones funcionan como plugins que permiten ampliar las capacidades de JARVIS sin modificar directamente el núcleo para cada funcionalidad.

Se dividen en dos grupos.

### Integraciones elementales

Son funcionalidades implementadas directamente dentro del código fuente de JARVIS.

- `recuerda`: almacena un dato utilizando una clave y un valor.
- `recupera`: obtiene un dato almacenado mediante su clave.
- `help`: muestra las integraciones elementales disponibles.
- `save_plan`: guarda un plan mediante la opción `G` durante su confirmación y solicita un nombre.
- `edit_plan`: permite modificar los parámetros de un plan guardado.
- `delete_plan`: elimina un plan almacenado.
- `execute_plan`: ejecuta un plan guardado.
- `ver planes`: muestra los planes disponibles.
- `ver grupos`: muestra los grupos existentes.
- `crear grupo nombre`: crea un grupo nuevo.
- `eliminar grupo nombre o ID`: elimina un grupo vacío.
- `configurar grupo nombre o ID trabajadores n`: modifica la cantidad de trabajadores de un grupo.
- `ver tareas nombre o ID`: muestra las tareas de un grupo.
- `cancelar tarea task_id`: cancela una tarea que todavía no ha comenzado.
- `clear`: limpia la terminal.
- `see_integrations`: muestra las integraciones secundarias y sus datos.
- `salir`: cierra JARVIS.

### Integraciones secundarias

Son funcionalidades implementables dentro de la carpeta `src/jarvis/ai/integrations/`.

Su arquitectura está diseñada para facilitar la creación, modificación y administración de nuevas capacidades sin alterar directamente el núcleo del sistema.

Las instrucciones para desarrollar nuevas integraciones se encuentran en la documentación de dicha carpeta.

### Tipos de datos de integraciones

Cada integración puede registrar y administrar sus propios tipos de datos mediante `DataTypeManager`.

Características:
- Los tipos se identifican mediante cuenta, integración y nombre.
- Diferentes integraciones pueden utilizar el mismo nombre sin generar conflictos.
- Cada integración puede renombrar sus tipos sin perder los datos almacenados.
- Una integración no puede modificar ni eliminar los tipos pertenecientes a otra.

## Memoria persistente

JARVIS utiliza SQLite para almacenar información de manera persistente.
Dichas tablas SQLite usa los apoyos de la libreria de Jarvis  `DataTypeManager`  

### Tabla de memoria

| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER AUTOINCREMENT | Identificador único del registro. |
| key | TEXT UNIQUE | Clave utilizada para identificar el dato. |
| value | TEXT | Información almacenada como texto. |

>Esta tabla es un prototipo inicial que puede ser cambiado en un futuro

### Tabla de planes

| Campo | Tipo | Descripción |
|---|---|---|
| id | INTEGER AUTOINCREMENT | Identificador único del plan. |
| name | TEXT UNIQUE | Nombre del plan. |
| actions | TEXT | Acciones codificadas en formato JSON. |
| parameters | TEXT | Parámetros necesarios para ejecutar las acciones. |
| requires_confirmation | INTEGER | Indica si necesita confirmación (0 o 1). |
| created_at | TEXT | Fecha y hora de creación. |
| updated_at | TEXT | Fecha y hora de última modificación. |

Estas estructuras constituyen la implementación inicial de la memoria y podrán ampliarse conforme evolucionen las necesidades del sistema.

## Estructuras de comunicación

JARVIS utiliza `dataclasses` para establecer formatos estandarizados de comunicación entre sus componentes.

### `InputData` — Entrada

- `text`: instrucción recibida (`str`).
- `timestamp`: momento de recepción (`datetime`).
- `source`: origen de la instrucción (`str`).

### `AnalysisResult` — Análisis

- `intent`: intención identificada (`str`).
- `entities`: elementos relevantes extraídos (`dict`).
- `confidence`: nivel de confianza estimado (`float`).
- `understood`: indica si la instrucción fue comprendida (`bool`).

### `AnalysisBatch` — Análisis múltiple

- `results`: lista de resultados de análisis correspondientes a las intenciones identificadas (`list[AnalysisResult]`).

### `Action` — Acción individual

- `name`: nombre de la acción (`str`).
- `parameters`: parámetros necesarios para ejecutarla (`dict`).

### `ActionPlan` — Plan de acción

- `actions`: acciones propuestas (`list[Action]`).
- `parameters`: parámetros necesarios para el plan (`dict`).
- `requires_confirmation`: indica si se necesita autorización (`bool`).
- `reason`: justificación del plan (`str`).

### `ExecutionResult` — Resultado de ejecución

- `success`: indica si la ejecución fue exitosa (`bool`).
- `output`: resultado obtenido (`str`).
- `error`: información del error, si existe (`str | None`).

### `IntegrationParameter` — Parámetro de integración

- `name`: nombre del parámetro (`str`).
- `description`: descripción de su función (`str`).
- `type`: tipo de dato esperado (`type`).
- `required`: indica si es obligatorio (`bool`).

### `IntegrationDefinition` — Definición de integración

- `name`: nombre de la acción ejecutada por la integración (`str`).
- `description`: descripción de su funcionalidad (`str`).
- `version`: versión de la integración (`str`).
- `parameters`: parámetros necesarios (`list[IntegrationParameter]`).
- `handler`: función encargada de ejecutar la acción (`Callable[[dict], str]`).
- `visible`: determina si aparece en el comando `see_integrations` (`bool`). Su visibilidad no determina si puede ejecutarse.

Estas estructuras permiten mantener una comunicación consistente, facilitar las pruebas y reducir las dependencias entre componentes.

## Hoja de ruta

### Fase 1 — Núcleo inicial

**Estado: Completada**

- Estructura inicial del proyecto.
- Detección del sistema y hardware.
- Memoria persistente con SQLite.
- Procesamiento básico de comandos.
- Pruebas automatizadas.

### Fase 2 — Portabilidad y configuración

**Estado: Completada**

- Almacenamiento adecuado para cada sistema operativo.
- Configuración centralizada.
- Rutas independientes de la ubicación del proyecto.
- Preparación para Windows y Linux.

### Fase 3 — Cerebro e inteligencia

**Estado: En desarrollo**

- Desarrollo de una inteligencia artificial propia.
- Selección de capacidades según el hardware disponible.
- Comprensión de instrucciones y razonamiento.
- Funcionamiento local y sin conexión siempre que sea posible.

Esta fase se divide en las siguientes subfases:

#### 3.1. Arquitectura de inteligencia

**Estado: Completada**

- Diseñar la estructura interna del cerebro de JARVIS.
- Definir los componentes y su comunicación.
- Establecer una arquitectura modular, independiente y ampliable.

#### 3.2. Procesamiento del lenguaje

- Implementar un sistema propio de procesamiento del lenguaje.
- Desarrollar tokenización y normalización de texto.
- Identificar palabras, estructuras y elementos relevantes de las instrucciones.

#### 3.3. Comprensión de intenciones

- Reconocer las intenciones del usuario.
- Identificar entidades, parámetros y contexto.
- Relacionar instrucciones con las capacidades de JARVIS.
- Reconocer múltiples intenciones dentro de una misma instrucción.

#### 3.4. Motor neuronal propio

- Desarrollar las bases de una red neuronal desde cero.
- Implementar operaciones, capas y funciones de activación.
- Crear sistemas propios de inferencia.
- Desarrollar arquitecturas neuronales ampliables.

#### 3.5. Entrenamiento y aprendizaje

- Implementar algoritmos propios de entrenamiento.
- Crear y preparar conjuntos de datos.
- Entrenar modelos pequeños especializados.
- Evaluar resultados y mejorar los modelos mediante entrenamiento controlado.
- Implementar sistemas de guardado y recuperación de checkpoints.

#### 3.6. Memoria contextual

- Incorporar contexto a las conversaciones.
- Relacionar información actual con recuerdos anteriores.
- Mejorar la recuperación y utilización de información almacenada.

#### 3.7. Razonamiento y planificación

- Desarrollar mecanismos para analizar instrucciones.
- Dividir tareas complejas en pasos.
- Evaluar alternativas y seleccionar acciones.
- Gestionar errores y resultados inesperados.

#### 3.8. Integración con las capacidades de JARVIS

- Conectar la inteligencia con los módulos internos.
- Traducir decisiones en acciones.
- Validar resultados y gestionar respuestas.

#### 3.9. Integración opcional de modelos externos

- Permitir conexiones con modelos de inteligencia artificial externos.
- Crear una interfaz independiente del proveedor o modelo.
- Mantener el funcionamiento de las capacidades propias sin conexiones externas.
- Permitir activar o desactivar estas integraciones.

#### 3.10. Optimización y evaluación

- Optimizar el rendimiento y consumo de recursos.
- Reducir transferencias innecesarias entre CPU y GPU.
- Mantener parámetros, gradientes y estados del optimizador en el dispositivo de procesamiento.
- Mejorar la utilización de memoria y procesamiento paralelo.
- Evaluar precisión, velocidad y calidad de respuestas.
- Mejorar la compatibilidad con diferentes dispositivos.
- Realizar pruebas de funcionamiento sin conexión.

#### 3.11. Consolidación del cerebro

- Integrar todos los componentes de inteligencia.
- Verificar su funcionamiento conjunto.
- Documentar la arquitectura y los mecanismos de aprendizaje.
- Preparar el sistema para las siguientes fases del proyecto.

### Fase 4 — Sistema de voz

- Reconocimiento de voz.
- Síntesis de voz.
- Activación por voz, si el hardware lo permite.
- Conversación hablada.

### Fase 5 — Memoria avanzada

- Memoria a corto y largo plazo.
- Contexto de conversaciones.
- Organización y recuperación inteligente de información.
- Control del usuario sobre sus recuerdos.

### Fase 6 — Herramientas y automatización

- Ejecutar tareas locales autorizadas.
- Administrar archivos y carpetas.
- Automatizar tareas repetitivas.
- Sistema de permisos y confirmaciones.

### Fase 7 — Internet y conocimiento

- Acceso opcional a Internet.
- Búsqueda de información.
- Consulta de fuentes y verificación.
- Funcionamiento sin Internet cuando no sea necesario.

### Fase 8 — Interfaz y experiencia

- Interfaz gráfica.
- Panel de configuración.
- Historial de conversaciones.
- Personalización de voz y comportamiento.

### Fase 9 — Adaptabilidad y multiplataforma

- Detección de recursos disponibles.
- Ajuste automático de capacidades.
- Preparación para dispositivos de menor potencia.
- Evaluación de compatibilidad con Android.

### Fase 10 — Seguridad, optimización y distribución

- Protección de datos y permisos.
- Optimización de rendimiento.
- Pruebas de estabilidad.
- Instaladores y distribución gratuita.
- Documentación final.

## Diseño de inteligencia artificial

### Objetivo

Desarrollar una inteligencia artificial propia desde cero, capaz de comprender instrucciones, analizar información, aprender y ejecutar tareas mediante las capacidades de JARVIS.

El sistema será independiente de modelos y servicios externos, aunque permitirá utilizarlos opcionalmente para ampliar sus capacidades.

### 1. Procesamiento y comprensión

- Procesamiento y normalización del lenguaje.
- Tokenización y análisis de texto.
- Identificación de intenciones del usuario.
- Reconocimiento de entidades, parámetros y contexto.
- Interpretación progresiva de instrucciones ambiguas o incompletas.

### 2. Inteligencia y razonamiento

- Desarrollo de mecanismos propios de razonamiento.
- Análisis de información y evaluación de alternativas.
- Planificación y división de tareas complejas.
- Selección de acciones según la intención y el contexto.
- Gestión de errores y situaciones inesperadas.

### 3. Redes neuronales propias

- Desarrollo de redes neuronales desde cero.
- Implementación de operaciones, capas y funciones de activación.
- Creación de modelos pequeños especializados.
- Implementación de mecanismos propios de inferencia.
- Optimización para diferentes capacidades de hardware.

### 4. Aprendizaje y entrenamiento

- Desarrollo de algoritmos propios de entrenamiento.
- Creación y preparación de conjuntos de datos.
- Entrenamiento de modelos especializados.
- Evaluación de precisión y rendimiento.
- Mejora de modelos mediante entrenamiento controlado.
- Administración de parámetros y checkpoints.

### 5. Memoria y contexto

- Utilización de información almacenada para comprender instrucciones.
- Gestión del contexto de las conversaciones.
- Relación entre información actual y recuerdos anteriores.
- Recuperación de información relevante.
- Adaptación de las respuestas según el contexto disponible.

### 6. Ejecución de acciones

- Transformación de instrucciones en acciones.
- Validación de las acciones antes de ejecutarlas.
- Comunicación con las capacidades internas de JARVIS.
- Verificación de resultados.
- Gestión de permisos y confirmaciones cuando sean necesarias.

### 7. Integraciones externas opcionales

- Posibilidad de utilizar modelos de IA existentes.
- Compatibilidad con diferentes modelos y proveedores.
- Integración independiente del motor principal.
- Activación y desactivación de conexiones externas.
- Funcionamiento de las capacidades propias sin depender de estas integraciones.

### 8. Independencia y optimización

- Funcionamiento local y sin conexión a Internet.
- Ausencia de dependencias obligatorias de motores externos.
- Optimización del consumo de memoria y procesamiento.
- Adaptación a los recursos disponibles.
- Evaluación continua de precisión, velocidad y estabilidad.

### Principios de desarrollo

La inteligencia de JARVIS se desarrollará progresivamente, priorizando la comprensión de sus mecanismos internos y la creación de tecnología propia.

Se evitará depender de soluciones externas cuando sea posible, sin descartar su utilización opcional cuando aporten mejoras significativas.

El aprendizaje de los modelos será controlado y evaluado. La memoria de JARVIS y el entrenamiento de sus redes neuronales serán mecanismos independientes.

## Pruebas

El proyecto utiliza la biblioteca `unittest` de Python para realizar pruebas automatizadas de sus componentes.

Para ejecutar todas las pruebas desde la raíz del proyecto, utiliza PowerShell:

```powershell
python -m unittest discover -s . -v
```

También se puede utilizar el comando:

```powershell
test_jarvis
```

Las pruebas permiten verificar el funcionamiento de los componentes, detectar errores y comprobar que las modificaciones no afecten las funcionalidades existentes.

Se incorporarán nuevas pruebas conforme avance el desarrollo.

## Principios del proyecto

- **Gratuito:** sin servicios de pago obligatorios ni suscripciones necesarias.
- **Local primero:** las funciones esenciales deben trabajar sin Internet siempre que sea posible.
- **Python como lenguaje principal:** dependencias externas únicamente cuando aporten un beneficio justificado.
- **Adaptable:** ajustar las capacidades al hardware disponible.
- **Portable:** evitar depender de una computadora o sistema operativo específico.
- **Privacidad:** los datos personales permanecen bajo el control del usuario.
- **Modular:** cada capacidad debe poder mantenerse, sustituirse o desactivarse independientemente.
- **Código limpio:** priorizar soluciones sencillas, eficientes y fáciles de mantener.

---

Proyecto iniciado con fines principalmente educativos, de investigación y desarrollo.

**JARVIS — Construyendo inteligencia propia, paso a paso.**