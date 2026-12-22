# Maxwell's Hoard

Ingeniería física local para piezas planas: conducción térmica estacionaria y elasticidad en tensión plana con elementos finitos. [English](README.md)

![Maxwell's Hoard](app-icon.png)

## Qué es

Maxwell's Hoard resuelve en local problemas de **conducción térmica estacionaria** y **elasticidad lineal en tensión plana** para piezas planas, con elementos finitos cuadráticos. Informa del balance de energía o del equilibrio de fuerzas de cada cálculo e incluye casos de referencia analíticos para comprobar el solver.

Maxwell registra la definición del problema y las hipótesis con cada cálculo guardado. Si faltan apoyos, vías de salida del calor o propiedades necesarias del material, puede devolver preguntas.

## Qué hace

- **Modelo del problema** (JSON, SI, °C): perfil rectangular con espesor uniforme y regiones rectangulares para distintos materiales, huecos, fuentes de calor (`power` en W o `q` en W/m³) o convección en caras. La convección en caras también puede abarcar toda la placa. Los bordes térmicos admiten temperatura fija, convección (`h`, `t_inf`), flujo y aislamiento. Los bordes elásticos admiten empotramientos, apoyos deslizantes (`fixed` con `dofs` igual a `x` o `y`), fuerzas totales, presión y bordes libres. El modelo también admite gravedad, sondas y requisitos con mínimos o máximos para magnitudes como `max_temperature`, `region_avg_temperature:<id>`, `max_displacement`, `max_von_mises`, `safety_factor`, `mass` y valores de sondas.
- **Solver** con triángulos de seis nodos (T6) sobre una rejilla alineada con los bordes de región y tramos de contorno, integración de grado 4 y resolución dispersa directa. El cálculo térmico devuelve temperaturas extremas y sus posiciones, medias por región y **balance de energía**. El balance compara el calor aportado por las fuentes y el flujo prescrito en los bordes con el calor neto que sale por convección en bordes y caras y por los bordes a temperatura fija. El cálculo elástico devuelve máximos y posiciones de desplazamiento y tensión de von Mises, **equilibrio de fuerzas**, y masa y factor de seguridad frente al límite elástico cuando están definidos. La comprobación de equilibrio suma las fuerzas aplicadas y las reacciones en los apoyos en cada eje. Ambos devuelven valores de sondas. Los mapas de campo están disponibles en cálculos de hasta 30 000 elementos.
- **Datos que faltan → preguntas**: pieza (o trozo separado) que aún puede moverse como sólido rígido, cuerpo sin salida de calor, material sin la propiedad que la física necesita; el resultado es `needs-input` con la pregunta que hay que hacer.
- **Referencias analíticas** para una viga en voladizo (flexión más cortante de Timoshenko, tensión de flexión a media luz), una placa cuadrada calentada uniformemente (serie de Fourier doble) y una pared con temperatura fija y convección (resistencias térmicas). La viga y la placa también comprueban la respuesta al duplicar la carga o la fuente de calor.
- **Estudio de refinamiento de malla** con niveles ×1, ×2 y ×4 por defecto y cambios entre mallas. Si los tres últimos niveles tienen la misma razón de refinamiento, informa del estado de convergencia y, si el resultado converge de forma monótona, del orden observado, la extrapolación de Richardson y el error estimado. La falta de convergencia puede indicar un punto singular o una malla aún demasiado gruesa. Los picos de tensión en esquinas entrantes y extremos de bordes empotrados son singulares y pueden crecer al refinar la malla. Su magnitud depende de la malla, lo que impide usarla para predecir el fallo del material en esos puntos.
- **Comparación de variantes**: `{name, changes: {ruta.con.puntos: valor}}`; los elementos de lista se direccionan por id o etiqueta (`regions.vent.x0`, `boundary.equipment.fy`). Veredictos frente a los requisitos.
- **Diseño inverso** con 1–3 parámetros, un objetivo y requisitos. Evalúa en la malla de búsqueda todas las combinaciones de una rejilla de valores discretos de los parámetros y ordena los candidatos factibles. Comprueba los finalistas en una malla más fina por defecto, con los casos de carga reservados que se hayan indicado. Hay una recomendación si un finalista supera todas las comprobaciones. La frontera de compromisos, cuando hay una segunda magnitud, usa los candidatos que cumplen los requisitos en la malla de búsqueda.
- **Geometría de Vulcan's Hoard** o de un archivo STL subido. La importación sustituye el perfil y conserva la física, los materiales, las condiciones y las regiones con material del problema. Convierte las aberturas en regiones vacías a una resolución de muestreo que figura en el informe, junto con la diferencia de volumen y la coherencia a través del espesor.
- **Comprobaciones de entrada** que preguntan por dónde sale el calor de un cuerpo sin salida térmica y por el límite elástico de los materiales cuando lo exige un requisito de factor de seguridad. Los niveles de refinamiento deben crecer y producir mallas más finas. La importación STL comprueba que la extrusión sea recta y rechaza cajeados ciegos, fondos y paredes cónicas.
- **Registros** de cálculos, refinamientos, variantes, búsquedas y verificaciones de referencias completados. Se guardan en JSON en `data/records` por defecto, con los datos de entrada del cálculo y la salida resumida, incluidas las hipótesis cuando proceden. Los registros de cálculo omiten los mapas de campo.

Los ejemplos incluyen disposiciones de ventilación para una placa con dos fuentes de calor y un límite de 85 °C (la ventilación de la derecha falla), y un soporte comparado en acero y aluminio con tres espesores. La búsqueda del soporte descarta el finalista más ligero en las comprobaciones reservadas, que incluyen un 25 % más de carga.

## La página

A la izquierda, los estudios guardados; en el centro, la pieza con su mapa; a la derecha, sus medidas, material, zonas, bordes y límites. Cada cambio se calcula al momento sin guardarlo. **Guardar el cálculo** lo conserva como estudio. Al elegir una zona en la lista o en el dibujo se marca en los dos sitios. En **Variantes** se prueban varios valores de una medida, un material o una carga, y se busca el mejor diseño entre dos límites. El problema entero sigue disponible como JSON.

## Preguntas desde otras apps

- **¿Aguanta el calor?** Con una pieza STL y los vatios que disipa, calcula su temperatura en aire quieto y dice hasta cuántos vatios llega (`maxwell_stands_heat`).
- **¿Aguanta el peso?** Con una pieza STL y los kilos, la sujeta por un lado, cuelga el peso del opuesto y dice cuánto se dobla y cuánto soporta con un margen de 2 (`maxwell_holds_weight`).

Las dos valen para piezas de grosor constante; con otras formas contestan que no se puede decir. El plástico se toma como macizo. El límite de cada material es una primera cifra que se puede cambiar en la pregunta. Cada respuesta queda guardada como estudio, enlazada con su pieza.

Los estudios se ven al pulsar Espacio, con su mapa de color, y salen como informe Markdown, imagen PNG, JSON o CSV.

## Cómo ejecutarlo

Requiere Python 3.11 o superior.

Windows:

```powershell
git clone https://github.com/Luissalet/MaxwellsHoard.git
cd MaxwellsHoard
python -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python -m maxwell   # http://127.0.0.1:5243
```

Linux y macOS:

```sh
git clone https://github.com/Luissalet/MaxwellsHoard.git
cd MaxwellsHoard
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m maxwell   # http://127.0.0.1:5243
```

Para las pruebas, instala `".[test]"` en el entorno virtual y ejecuta `python -m pytest`. Pasa `--port <puerto>` a `python -m maxwell` para cambiar el puerto local.

Usa `MAXWELL_DATA` para cambiar el directorio de datos de la aplicación web y de las herramientas de estudio. Usa `VULCAN_URL` para importar modelos desde otra URL base (por defecto, `http://127.0.0.1:5186`).

La interfaz utiliza el idioma del navegador para los controles en castellano e inglés. En **Comparar estudios guardados** se puede buscar por nombre, elegir dos cálculos de la misma física y ver valores, unidades y diferencias con signo sin ejecutar el solver. La comparación muestra primero las diferencias, enlaza las revisiones de geometría y se puede descargar en CSV. Desde la ficha se puede recalcular el mapa con la entrada y el refinamiento guardados sin crear otro registro. En un cálculo térmico, «Probar otra carga térmica» añade potencia a toda la placa o a una zona rectangular y abre la comparación del nuevo caso con el original. El selector sugiere el cálculo base y muestra los candidatos de la misma física. En elasticidad, «Probar otra fuerza» aplica una fuerza adicional en N a un borde o tramo y compara el nuevo caso con el original. Desde un estudio de variantes o diseño inverso se puede resolver una variante guardada con sus cambios y malla, conservando el enlace al estudio de origen. El barrido térmico prueba varias potencias adicionales sobre la placa entera y conserva una fila por potencia con la temperatura máxima y el cumplimiento de requisitos. La comparación muestra los cambios de entrada y se puede guardar con una dirección de familia que abre el resultado y sus dos referencias. Desde la ficha se puede comprobar la convergencia con el refinamiento original como referencia, ajustar niveles y magnitudes y consultar los valores por malla. Las mediciones se pueden descargar en CSV o enviar como conjunto de datos.

## API HTTP

| Método | Ruta | Para qué |
| --- | --- | --- |
| GET | `/api/health` | Nombre del servicio (`maxwell-hoard`) y versión |
| GET | `/api/materials` | biblioteca de materiales nominales |
| GET | `/api/examples`, `/api/examples/{id}` | ejemplos resueltos |
| POST | `/api/check` | Valida un problema directamente o dentro de `{problem}` con un cálculo en malla gruesa que no se guarda |
| POST | `/api/solve` | `{problem, refine, field, save}`; con `save: false` no guarda el estudio |
| GET | `/api/records/{id}/field.png` | mapa de color de un cálculo guardado |
| POST | `/api/refinement` | `{problem, quantities, levels}` |
| POST | `/api/compare` | `{problem, variants, refine}` |
| POST | `/api/search` | `{problem, parameters, objective}` con `holdout`, `search_refine`, `check_refine`, `finalists` y `tradeoff` opcionales |
| POST | `/api/import` | Indica uno de `model_id` (Vulcan) o `stl_base64`. Admite `problem`, `resolution_mm` y `thin_axis` opcionales, y `units` (`mm`, `cm`, `m`, `in`) y `name` al subir un archivo |
| GET | `/api/references` | Lista los casos de referencia analíticos |
| POST | `/api/references/{case}` | Ejecuta una referencia con el parámetro de consulta `refine` opcional |
| GET | `/api/records`, `/api/records/{id}` | estudios guardados |
| GET | `/api/studies/compare`, `/api/studies/compare.csv` | comparación guardada o CSV |
| POST | `/api/records/{id}/mesh-study` | refinar un cálculo guardado con niveles y magnitudes elegidos |
| GET | `/api/records/{id}/refinement.csv` | descargar las mediciones de malla en CSV |
| GET | `/api/studies/projects` | buscar proyectos de Atlas por nombre |
| POST | `/api/records/{id}/power-sweep` | barrer potencias adicionales sobre la placa |
| POST | `/api/studies/compare/save` | guardar una comparación con dirección de familia |
| POST | `/api/records/{id}/variant-solve` | resolver y guardar una variante del estudio |
| POST | `/api/records/{id}/elastic-case` | guardar un caso con fuerza adicional en un borde |
| GET | `/api/records/{id}/report.md` | descargar un informe del estudio en Markdown |
| POST | `/api/records/{id}/thermal-case` | guardar un caso con potencia adicional y enlazar su base |
| POST | `/api/studies/comparison/dataset` | enviar una comparación como conjunto de datos |
| POST | `/api/records/{id}/replay` | recalcular el mapa de un cálculo guardado |
| GET | `/api/records/{id}/geometry.stl` | descargar el STL de la revisión guardada |
| POST | `/api/family/from-variant` | recibir una revisión de geometría de un proyecto |
| POST | `/api/studies/{id}/publish`, `/api/studies/{id}/send/{action}` | publicar o enviar un estudio guardado |

`/api/check` devuelve el diagnóstico en el cuerpo de la respuesta con HTTP 200. En las rutas de cálculo e importación, los errores de problema devuelven HTTP 422 con `{status, error, questions}` dentro de `detail`. Los errores de esquema usan el detalle de validación del framework.

Al subir un STL con `units` distinto de `mm`, la importación interpreta el valor de `resolution_mm` en las unidades de las coordenadas del STL.

## Límites

- Bidimensional: tensión plana para elasticidad y conducción en el plano para el calor (con convección en caras opcional). Sin sólidos 3D, fluidos, radiación (salvo dentro de un coeficiente de convección), contacto, pandeo, plasticidad, fatiga, transitorios ni propiedades dependientes de la temperatura.
- La geometría es rectangular (exacta) o una aproximación escalonada de un perfil importado; los huecos curvos elevan las tensiones máximas locales.
- Los materiales son valores nominales de hoja de datos; hay que confirmarlos en piezas reales. Un solver convergente puede resolver el problema equivocado: las condiciones son responsabilidad del ingeniero, por eso se muestran siempre.

## Conexión con Faustus y Hoard Hub

`faustus-plugin.json` registra Maxwell como plugin de Faustus. Declara un arranque explícito de la web con un puerto adaptable. El botón de Faustus abre el panel compartido con el problema actual, las variantes y el borrador de búsqueda (incluido JSON incompleto), junto con la última operación, el cuerpo exacto de la petición y su resultado resumido. La conversación, el modelo y las herramientas se quedan en Faustus.

El bloque `x-knowledge` del manifiesto dice a la memoria central de la familia qué sabe esta app: los tipos que escribe (`record`); no emite eventos. Ver docs/KNOWLEDGE.md del Hub.

El panel usa `/api/copilot/info`, `/api/copilot/panel.js`, `/api/copilot/proxy` y `/api/copilot/launcher.js`. Usa `MAXWELL_FAUSTUS_URL` o la variable compartida `HOARD_FAUSTUS_URL` para indicar la dirección preferida de Faustus. Usa `HOARD_FAUSTUS_TOKEN` si la conexión a Faustus requiere un token y `HOARD_HUB_URL` para indicar la dirección del Hub para la detección alternativa.

Los registros, ejemplos y referencias analíticas se abren por su dirección de familia. La comparación de dos cálculos enlaza el modelo y la revisión de cada geometría y el diseño electrónico al que se adjuntó cada estudio. Desde la ficha se puede copiar la dirección, ver elementos relacionados, publicar el resumen en la memoria central y conservar los enlaces confirmados al enviar medidas, convertir una comparación en un conjunto de datos o adjuntar una carcasa estudiada a un diseño electrónico. El conjunto de datos de una comparación incluye las dos referencias de estudio, sus revisiones de geometría, los valores y sus diferencias. Desde la ficha se puede descargar el informe Markdown con las magnitudes, la geometría y los datos exactos de entrada y salida, o guardar el mismo informe como archivo del proyecto en Atlas. Al enviar un estudio, el selector busca proyectos por nombre en Atlas y rellena su dirección, revisión y ámbito. Se pueden introducir los datos manualmente.

La importación admite el ID o la dirección de familia de un modelo. El perfil conserva la referencia y la revisión de la geometría. Si la variante llegó como un archivo revisado desde un proyecto, la ficha permite descargar los bytes de ese STL. El proyecto y el ámbito se mantienen al modificar el problema y guardar otro cálculo, de modo que se pueden enviar sus medidas desde la nueva ficha. Al recibir una revisión STL de un proyecto, Maxwell guarda un cálculo térmico base con la temperatura ambiente indicada en los bordes exteriores y sin fuentes aplicadas de calor.

MCP (stdio, `python -m maxwell.mcp_server`) expone las herramientas de Maxwell de forma independiente de la aplicación web. El descubrimiento de herramientas solo devuelve el catálogo. Una llamada va a la app si está abierta y se contesta ahí mismo si está cerrada; lo que hace un agente queda en el historial de la app en los dos casos.

| Grupo | Herramientas |
| --- | --- |
| Lecturas puras (indicación de solo lectura, usables en modo Plan de Faustus) | `maxwell_examples`, `maxwell_materials`, `maxwell_check` |
| Cálculo y estudios | `maxwell_solve`, `maxwell_solve_variant`, `maxwell_power_sweep`, `maxwell_thermal_case`, `maxwell_elastic_case`, `maxwell_refinement`, `maxwell_refine_saved`, `maxwell_compare`, `maxwell_design_search` |
| Referencias y geometría | `maxwell_verify_reference`, `maxwell_import_geometry` |
| Registros | `maxwell_records`, `maxwell_compare_saved`, `maxwell_save_comparison`, `maxwell_replay_solve`, `maxwell_study_report`, `maxwell_refinement_csv` |
| Entregas de familia | `maxwell_from_variant`, `family_delivery_get`, `maxwell_publish_study`, `maxwell_send_study`, `maxwell_send_comparison`, `maxwell_project_choices` |

`maxwell_solve` devuelve un resultado resumido y el ID del registro al completar un cálculo. `maxwell_import_geometry` admite un ID de modelo o un `stl_path` local. `maxwell_records` lista estudios o lee un registro por ID.

El manifiesto solicita `plate-thermal-stress-check`, `measured-improvement` y `verification-loop` a la biblioteca de skills de la familia. Cuando el servidor MCP tiene una colección local disponible, expone `skills_list`, `skill_read`, `skills_library`, `skills_assign` y prompts `skill-<slug>`. El puente lee la colección en `MAXWELL_DATA_DIR` si está definida (por defecto, `data` junto al manifiesto) y se puede desactivar con `HOARD_SKILLS=0`. La selección se gestiona en la pestaña Skills del Hub.

## Estructura del proyecto

| Ruta | Contenido |
| --- | --- |
| `maxwell/fem.py`, `maxwell/model.py` | Solver de elementos finitos y modelo del problema |
| `maxwell/studies.py`, `maxwell/service.py` | Refinamiento, comparación, diseño inverso y registros |
| `maxwell/geometry_import.py` | Importación de perfiles STL |
| `maxwell/app.py`, `maxwell/static/` | API HTTP y página web |
| `maxwell/mcp_server.py` | Servidor MCP |
| `maxwell/hoard_link/` | Código compartido de la familia Hoard |
| `tests/` | Pruebas |
| `data/records/` | Directorio por defecto de los estudios guardados |
| `docs/` | Notas de investigación (en español) |

## Créditos

El solver usa NumPy y SciPy (licencias BSD). Maxwell funciona sin programas de mallado o cálculo separados.
