# Evaluaciones de producto

Arneses manuales de rendimiento, experiencia y corrección. No forman parte de
la suite unitaria ni se ejecutan automáticamente: los que usan Claude requieren
una sesión autenticada y consumen inferencia. Modelo fijado en cada archivo;
límites de turnos, presupuesto reportado por CLI y timeout por llamada. No se
introducen claves ni se desactivan las comprobaciones de permisos del cliente.

Todos los productos y resultados deben estar bajo `.kit-cache`. Usar una ruta
de salida nueva para cada ensayo y ejecutar desde la raíz del repositorio.
Consultar `python tests/evaluation/<archivo>.py --help` antes de ejecutar.

| Archivo | Qué mide | Referencia y límites |
| --- | --- | --- |
| `performance.py` | Preflight en corpus pequeño/ampliado, cambios Markdown/Python | Tiempo local, sin modelo; no mide calidad de recuperación |
| `conversation.py` | Primera entrevista, reanudación, cálculos; reglas mínimas/actuales/candidatas | Prompts controlados sin herramientas; no es prueba con personas |
| `workflow.py` | Instalación y turnos sobre un producto real en copia | Configuración y hooks; conservar todos los mensajes visibles, no sólo `result` |
| `design.py` | Creación de esquema con MCP o herramientas nativas | Netlist y ERC de KiCad independientes; pendiente revisar presentación visual por separado |
| `agent_read.py` | Inventarios exactos de esquema y PCB | Exportación KiCad y pcbnew; hashes de fuentes; fixture externo con licencia conservada |
| `edit_workflow.py` | Edición documental y reanudación con plan desactualizado | Candidato/plan/apply reales; tokens ajenos a title_block, hashes y hallazgos del gate; fixture mínimo, no instalación completa |
| `readonly_server.py` | Servidor experimental de 36 herramientas para el ensayo de lectura | Usa API privada del MCP fijado; no es integración distribuida ni confinamiento de rutas |
| `memory_workflow.py` | Selección UAMES y decisión contra fuente vigente en seis casos | Doce sesiones; respuestas esperadas fuera de la raíz del agente. La primera ronda fue invalidada por contaminación |
| `manufacturing_workflow.py` | Caso cerrado de PCB/BOM/candidato con MCP y herramientas nativas | Separar interrupción de cuota, resultado de agente y fixture posterior del evaluador |
| `endtoend.py` | Producto mediano por etapas (esquema, componentes, simulación, placa, cierre) en una copia nueva | Aprobaciones simuladas por el guion; oráculo ERC/DRC/netlist de KiCad por etapa; consume cupo del cliente |
| `layout_real.py` | Caso J: reorientar, rutear y simplificar una copia de una placa real | Copia sin pistas; Freerouting del producto, KiCad 10; mide cobre, vías, segmentos, giros y DRC |
| `inspect_manufacturing.py` | Contraste de netlist, pcbnew, BOM y geometría | `--offline` inspecciona otra carpeta; no atribuye el fixture al agente |
| `offline_board_fixture.py` | Construye la PCB de referencia del evaluador | Ejecutar con Python de KiCad sobre `offline-product`; no demuestra capacidad autónoma |
| `render_fixture_gerbers.py` | Superposición de cobre/contorno/PTH del fixture | Parser acotado de formatos lineales; rechaza macros/arcos/regiones, no es visor general |

Las métricas de entrada incluyen tokens de caché acumulados por llamada. No
son tamaño de contexto único ni factura. Registrar denegaciones y errores:
no confundir restricciones del ensayo con fallos de razonamiento. Una o dos
repeticiones permiten detectar problemas, no garantizar diferencias de velocidad.

Los informes de `docs/development` conservan conclusiones y límites. Los streams,
fuentes copiadas, respuestas y referencias completas quedan en la caché local;
no publicar datos de cuenta ni afirmar que un esquema aprobado por ERC demuestra
funcionamiento eléctrico o fabricación.

`design.py --local-library-control` prepara copias idénticas de las bibliotecas
para evitar que el confinamiento de lectura favorezca sólo al MCP. También
explica los prefijos de comandos permitidos. Conservar la comparación inicial
como experiencia del entorno y registrar este control como otro protocolo.

`agent_read.py` copia también las subhojas referenciadas. El protocolo 3 distingue
símbolos colocados (incluidos alimentación y gráficos, por lectura estructural)
de componentes exportados por netlist. Estos últimos se cotejan con KiCad antes
de puntuar. No admite inferir referencias para múltiples instancias de una misma
subhoja: ese caso necesita otro oráculo. La prueba jerárquica del protocolo 2
conserva su puntuación inicial y registra por separado la corrección del criterio.
