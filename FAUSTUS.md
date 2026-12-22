# Maxwell's Hoard — capacidades para Faustus

Arranque explícito con `python -m maxwell`. MCP stdio con `python -m maxwell.mcp_server`. Faustus recibe el borrador del problema y la última operación mediante el panel compartido. El catálogo MCP se puede descubrir con la aplicación web parada.

## Puede
- Resolver conducción térmica estacionaria 2D (fuentes por región, convección en bordes y caras, flujo, temperaturas fijas) con balance de energía.
- Resolver elasticidad lineal en tensión plana (empotramientos, apoyos deslizantes, fuerzas, presión, gravedad) con equilibrio de fuerzas, von Mises, masa y factor de seguridad.
- Convertir datos ausentes en preguntas (sujeción, salida de calor, propiedades de material).
- Verificar contra 3 referencias analíticas y estudiar refinamiento de malla con orden observado y detección de singularidades.
- Comparar variantes por rutas con veredicto frente a requisitos.
- Diseño inverso paramétrico (1-3 parámetros) con revalidación en malla fina y casos de carga reservados; frontera de compromisos factibles.
- Importar perfiles de espesor constante desde STL o desde un modelo de Vulcan's Hoard (API local, `VULCAN_URL`).
- Validar todas las caras de la extrusión antes del muestreo: rechazar fondos, vaciados ciegos y paredes inclinadas aunque coincidan tres secciones. Las tolerancias geométricas declaradas admiten el redondeo de STL float32.
- Guardar cada estudio con su entrada exacta.
- Contestar a dos preguntas sobre un STL de grosor constante: `maxwell_stands_heat` {path, power_w, material, ambient_c, limit_c} y `maxwell_holds_weight` {path, load_kg, material, held}. Devuelven `answer` {verdict yes|partly|no|unknown, text {es, en}, facts} y guardan el estudio. Con una pieza que no es una placa contestan `unknown`.
- Entregar un estudio como informe Markdown, mapa PNG, CSV de refinamiento o JSON (`x-family.materials`, tipo `record`).

La convección de coeficiente cero no fija temperatura. Un requisito de factor de seguridad pregunta por cualquier resistencia de material que falte; sin ese requisito se pueden calcular desplazamientos, pero el factor global queda indefinido. El refinamiento exige niveles crecientes y mallas distintas. El balance térmico sin flujo informa su resolución numérica. Los registros tienen IDs únicos y publicación atómica, preservando lectores deIDs anteriores.

Los registros, ejemplos y referencias tienen direcciones de familia declaradas en el manifiesto. En la ficha se puede copiar la dirección, consultar «Relacionado» y publicar en memoria un resumen del resultado.

`maxwell_compare_saved` compara cálculos de la misma física con magnitudes, unidades, diferencias, cambios de entrada y referencias de geometría. `maxwell_save_comparison` guarda ese resultado como un estudio con dirección permanente. La vista «Comparar estudios guardados» ofrece un CSV y el STL exacto cuando se conservó como archivo revisado. `maxwell_thermal_case` añade potencia a toda la placa o a una zona rectangular de un cálculo térmico guardado y crea un caso enlazado con su base. `maxwell_send_comparison` envía las dos revisiones y las diferencias como conjunto de datos y conserva el recibo. `maxwell_replay_solve` vuelve a calcular un mapa con la entrada y malla guardadas sin crear otro registro.

`maxwell_from_variant` recibe un STL de un proyecto con revisión y huella, guarda un cálculo térmico base y devuelve la referencia del estudio. `family_delivery_get` recupera el recibo de una entrega recibida. `maxwell_compare_saved` devuelve en `designs` los diseños electrónicos a los que se adjuntó cada cálculo. Maxwell puede enviar medidas como conjunto de datos o anexar una carcasa estudiada a un diseño electrónico si el destino ofrece la operación correspondiente. Los recibos confirmados incluyen un enlace al resultado en el destino.

`maxwell_solve_variant` resuelve una variante de una comparación o un finalista de diseño inverso con los cambios y la malla registrados. `maxwell_power_sweep` prueba varias potencias adicionales sobre la placa y guarda un estudio de variantes. `maxwell_elastic_case` añade una fuerza a un borde y enlaza el cálculo base. `maxwell_study_report` devuelve el informe Markdown. La acción `report` de `maxwell_send_study` lo guarda como archivo del proyecto. Si el cálculo conserva el proyecto y el ámbito de la variante recibida, se pueden omitir esos campos al enviar.

`maxwell_refine_saved` guarda una comprobación de malla desde la entrada original de un cálculo. `maxwell_refinement_csv` devuelve valores por nivel, tamaño de malla y unidades. `maxwell_project_choices` devuelve las referencias de los proyectos que coinciden con la búsqueda y su ámbito. `maxwell_send_study` puede enviar las mediciones de un refinamiento como conjunto de datos del proyecto.

## No puede (todavía)
- 3D, fluidos, radiación explícita, contacto, pandeo, plasticidad, fatiga, transitorios, propiedades dependientes de temperatura.
- Geometría curva exacta (los perfiles importados se escalonan; picos de tensión junto a huecos curvos sobreestimados).
- Identificación de parámetros desde medidas reales.

## Herramientas MCP
Las lecturas de ejemplos, materiales, validación, comparación guardada y recálculo de un mapa están declaradas como lecturas MCP. `POST /api/agent/call` admite las mismas herramientas que el puente stdio.

`maxwell_examples`, `maxwell_materials`, `maxwell_check`, `maxwell_solve`, `maxwell_stands_heat`, `maxwell_holds_weight`, `maxwell_solve_variant`, `maxwell_power_sweep`, `maxwell_thermal_case`, `maxwell_elastic_case`, `maxwell_refinement`, `maxwell_refine_saved`, `maxwell_compare`, `maxwell_design_search`, `maxwell_verify_reference`, `maxwell_import_geometry`, `maxwell_records`, `maxwell_compare_saved`, `maxwell_save_comparison`, `maxwell_replay_solve`, `maxwell_refinement_csv`, `maxwell_study_report`, `maxwell_from_variant`, `family_delivery_get`, `maxwell_publish_study`, `maxwell_send_study`, `maxwell_send_comparison` y `maxwell_project_choices`.

## Skills for the agents that connect

This app carries procedures from the skill library of the family's workspace for the agents that connect to it: `plate-thermal-stress-check`, `measured-improvement`, `verification-loop`. They are named in what an agent reads on connecting, read with `skills_list` and `skill_read`, searched and assigned with `skills_library` and `skills_assign`, and offered as prompts. The person chooses them on the skills page (`/api/agent/skills/page`) or in the hub's Skills tab; the `skills` block of `faustus-plugin.json` holds what the app asks for by default.
