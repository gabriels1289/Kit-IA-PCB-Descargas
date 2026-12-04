# Contexto, modelos y equipo

Usar un coordinador escritor. Delegar sólo preguntas independientes cuya revisión o ahorro
justifique el costo: cálculo y datasheet, revisión de manufactura, revisión eléctrica o
documentación. Máximo dos hijos, profundidad uno; no delegación recursiva. Esta política
del kit autoriza la delegación del proyecto sujeto a límites del entorno y usuario.

## Modelo/esfuerzo

La selección editable vive en .pcb-kit/models.json. Los adaptadores configuran cinco roles:
exploración (Explore en Claude; localiza fuentes y devuelve rutas), investigación (documentación
pública y datasheets con enlaces; sin enviar el diseño a buscadores), documentación (menor
costo/esfuerzo), ingeniería (razonamiento alto) y revisión (modelo de mayor capacidad para
riesgo/ambigüedad). Delegar exploración/investigación solo si la búsqueda es amplia; una consulta
corta la hace el coordinador. Al reiniciar un producto existente se agregan los roles nuevos a su
.pcb-kit/models.json sin tocar los que ya editó. Un Explore propio del usuario no se sobrescribe. Antes de iniciar el hijo comprobar disponibilidad
en la cuenta/cliente; si no existe, heredar modelo y registrar el límite. Nunca comprar acceso
ni cambiar silenciosamente el modelo del hilo principal.

Codex: model y model_reasoning_effort en TOML de cada agente.
Claude: aliases haiku/sonnet/opus y effort en frontmatter cuando la versión lo admita.
Gemini: modelo en frontmatter y modelConfigs.overrides por overrideScope del agente para
generateContentConfig.thinkingConfig.thinkingLevel (low/high). No mezclarlo con thinkingBudget.
max_turns/timeout_mins limita ejecución. Requiere Gemini CLI con soporte de modelConfigs
y un modelo que acepte ese nivel; verificar disponibilidad y overrides existentes.
No presentar el número de turnos o temperature como «esfuerzo de razonamiento».
No bajar capacidad en cálculos que dependen de seguridad/precisión para ahorrar tokens.
Se pueden cambiar modelos en .pcb-kit/models.json y repetir init para regenerar adaptadores.
El revisor de Codex usa por defecto gpt-6.1-sol con esfuerzo alto y no gpt-6-astra: un modelo
fijado que la cuenta no ofrece puede impedir iniciar ese agente. Quien disponga de astra puede
elegirlo en ese archivo; los productos ya iniciados conservan el modelo que tenían.

## Contrato de delegación

Dar objetivo concreto, raíz, commit/hash, fuentes mínimas, decisiones vigentes, alcance
lectura, plazo, modelo/esfuerzo y formato de salida. Resultado: conclusión, hallazgos por
gravedad, archivo/pin/red, fuente, prueba y límites; devolver un siguiente paso.
No entregar la respuesta esperada al revisor independiente.
El coordinador concilia desacuerdos, aplica cambios y revalida el área afectada.
No llamar independiente a dos revisiones realizadas por el mismo hilo.
Si el cliente no expone agentes, hacer revisión secuencial e informar esa diferencia.

## Ahorro de contexto

Entrada corta y referencia por disparador; no cargar todos los documentos por defecto.
CRG: firmware/scripts y relaciones de código. Graphify local: estructura del código y
encabezados/enlaces de documentación. Consultar primero contexto mínimo/impacto y
después líneas pertinentes del original. Si un MCP no está conectado, usar CLI/fuentes.
En CRG usar rutas relativas al repositorio para file_summary/changed_files y repo_root
explícito: la normalización de rutas absolutas Windows de 2.3.6 puede devolver cero
resultados aunque el archivo esté indexado. Corroborar todo resultado vacío en fuentes.
La extracción determinista de Graphify no interpreta semánticamente PDFs/imágenes;
resumir fuentes relevantes con trazabilidad en Markdown y luego indexar ese resumen.
No activar extracción LLM, embeddings, cuentas o uploads por defecto.

Para circuito: pcb.py net-graph exporta netlist pin-a-pin desde KiCad, conserva hashes y
genera .pcb-context/pcb-graph.json. pcb.py query --component U1 o --net VCC devuelve un
subconjunto y rechaza índices viejos; usarlo antes de leer el grafo completo. Contiene conectividad
del esquema, no retorno real, impedancia ni prueba de ruteo. CRG/Graphify no entienden
la física de una placa ni sustituyen ERC/DRC.

El preflight compara archivos, configuración, builder, root, versión y commit. Editar
fuentes invalida los índices. scripts/preflight.py corre síncronamente antes de CADA
prompt y de cada hijo/revisor. CRG publica mediante transacción SQLite en la misma
base con lectores abiertos; Graphify recarga el JSON actualizado. Sin índices vigentes,
volver a las fuentes directas. No afirmar porcentajes de ahorro no medidos.

Copilot/Cursor/OpenCode añaden roles nativos según la interfaz. Los modelos nuevos se
heredan hasta elegir IDs disponibles en esa cuenta; no copiar IDs de otra marca ni
inventar effort. Cursor admite opciones en model ID, Copilot herencia y OpenCode
provider/model. Cascade usa guías de rol y revisión secuencial cuando corresponde.

## Persistencia y cierre

docs/project: especificación y requisitos. docs/decisions: decisiones con autor/estado.
docs/planning: plan, roadmap y handoff actual. docs/sessions: cierres históricos.
docs/compliance y verification: aplicabilidad, pruebas y límites. docs/manufacturing:
proveedor, alternativas de fabricación/montaje, caja y checklist. releases: candidatos y archivos de entrega.
Una fuente licenciada/privada y los índices derivados no se respaldan automáticamente
en Git. Mantener las decisiones/documents propios y fuentes KiCad portables.
Handoff breve con archivo/commit, alcance, comandos/resultados, limitaciones, decisiones
pendientes y siguiente comando/pregunta. Los hooks recuerdan el cierre; no inventan hechos
ni generan una revisión semántica. Un cierre abrupto sólo deja evento técnico.
