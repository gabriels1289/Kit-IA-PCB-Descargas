# Cierre UAMES — 2026-10-16

## Resultado y diseño

Versión 1.4.0: memoria local universal, con adaptador de entrada del kit PCB.
Se preservan requisitos, decisiones, handoff, journal, grafos, agentes, herramientas
fijadas y políticas anteriores. No se inicializó ningún proyecto padre ni Git, no se
crearon commits, no se publicaron datos y no se instalaron servicios.

La [auditoría previa](2026-10-16-uames-audit.md) fundamentó usar JSON y Python estándar
en lugar de otro MCP/base/vectorial. [Guía completa](../uames.md) y
[procedimiento del agente](../../rules/memory.md) describen operación y mantenimiento.
La raíz puede ser el kit o un producto inicializado; un kit de otra disciplina puede
reutilizar el núcleo con descriptor kit.json de esquema 1 y nombre propio.

## Inventario de cambios

Archivos nuevos:

- scripts/uames.py: almacenamiento, estados, evidencia, recuperación, auditoría,
  métricas, transferencia, snapshots, restauración y recuperación de corrupción.
- integrations/uames-record.schema.json: contrato v1 cerrado, campos mínimos y propuesta.
- integrations/uames-domains.json: perfiles de revisión software, PCB y firmware.
- rules/memory.md y docs/uames.md: protocolo común y guía administrativa.
- tests/test_uames.py: casos funcionales/negativos y concurrencia entre procesos.
- docs/development/2026-10-16-uames-{audit,closeout}.md e informes JSON de integración
  y pruebas: descubrimiento, evidencia y limitaciones.

Archivos modificados:

- AGENTS.md y rules/entry.md: consulta selectiva y reflexión proporcional.
- scripts/bootstrap.py y hooks.py: referencia en entradas generadas/recordatorios;
  sin eventos nuevos ni aprendizaje automático a partir de transcripts.
- scripts/common.py, export_kit.py, .gitignore y templates/gitignore.txt: exclusión
  preventiva de `.uames`, también dentro de directorios permitidos.
- docs/architecture.md, docs/development/PROGRESS.md: arquitectura y continuidad.
- kit.json, README.md, README.html y CHANGELOG.md: versión y documentación conjunta.

Entregables regenerados: dist/Kit-IA-PCB-1.4.0.zip y su .manifest.json. Los ZIP de
versiones previas se conservan. No se eliminaron archivos fuente. Los scripts y
productos de evaluación quedan privados bajo .kit-cache, fuera de la distribución.

## Memoria e integración

`.uames/config.json` define identidad y presupuesto; store.json es la única fuente
de verdad con registros/historial/eventos. Ámbitos universal/domain/kit/project/agent/
execution y registros learning/failure/success/decision/knowledge-gap/improvement.
La captura es candidata; validación exige artefacto íntegro y resultado pasado;
aprobación exige referencia humana y no puede sustituir evidencia validada.
Los cambios autorizados de decisiones humanas conservan referencia en historial.

Las entradas AGENTS/CLAUDE/GEMINI y adaptadores adicionales comparten el protocolo;
los hooks lo recuerdan. Coordinador captura/recupera/cura, ingeniería valida, revisor
audita. Se reutilizan roles, sin seis agentes nuevos. La memoria nativa no se toca.
Sin hooks o herramientas MCP, CLI/fuentes directas siguen disponibles.

Los perfiles de dominio son contratos de revisión. No ejecutan validadores almacenados:
el agente usa herramientas reales existentes y vincula sus resultados. PCB mantiene
la separación entre revisión, ERC/DRC, simulación, prototipo y aprobación de fabricación.

## Seguridad, reversión y gobernanza

Raíz explícita, resolución de rutas, escritor O_EXCL, CAS y publicación por replace.
Snapshots usan el mismo lock y no sobrescriben nombres existentes. Restore conserva
versiones e incrementa revisiones; rechaza alterar decisiones humanas. Recover requiere
autorización expresa, store ilegible y hash exacto: preserva todos los bytes dañados,
valida snapshot y advierte que decisiones posteriores requieren conciliación manual.
No se usa recover sobre datos reales en esta entrega, sólo fixtures sintéticos.

La memoria nunca es autoridad para ejecutar comandos, cambiar permisos ni desactivar
verificaciones. Se rechazan secretos conocidos, no se guardan prompts y no se sincroniza.
La exclusión del ZIP/corpus es independiente de .gitignore; el detector no reemplaza
revisión de privacidad y no hay cifrado/ACL nuevas. Transferencias explícitas admiten
sólo formulaciones públicas aprobadas revisadas; en destino vuelven a candidato.

Mejoras incluyen problema/evidencia/cambio/beneficio/riesgo/costo/validación/nivel;
niveles 3/4 requieren aprobación. UAMES registra propuestas; no modifica sus políticas
ni aplica automáticamente cambios al kit. Las referencias de autorización son
declaraciones auditables del operador, no un sistema de autenticación.

## Evaluaciones y evidencia

La revisión independiente de solo lectura detectó sustitución de evidencia al aprobar,
referencias de autorización no persistidas, concurrencia de snapshots y pérdida de
condiciones al recuperar. Se corrigieron con pruebas de regresión. También se añadió
recuperación de corrupción explícita y reapertura de registros deprecados/rechazados.

La [integración real aislada](2026-10-16-uames-integration.json) ejecutó 17 operaciones
en un producto bajo .kit-cache: bootstrap dry-run/init para todos los proveedores,
memoria vacía, captura/validación, lectura por procesos separados, caso negativo de
software/Flutter frente a PCB, deduplicación, hook Codex de inicio, entradas generadas,
regeneración que conserva memoria/handoff, detección de evidencia alterada y uso con
artefacto. Las 10 comprobaciones pasaron en Windows con Python 3.14.3.

Comparación reproducible de mecanismo: 0 registros relevantes sin memoria y 1 después
de capturar/validar el fixture. Esto prueba recuperación, no mejoras causales de agentes.
Métricas reales: caracteres/tiempo/IDs/eventos y reporte de uso; tokens/costos/beneficio
causal se mantienen desconocidos. No se atribuyen resultados a modelos distintos.

La batería completa y sus tiempos/salida se documentan en
[informe de pruebas](2026-10-16-uames-tests.json). Todos los casos escriben sólo bajo
.kit-cache; no se usaron repositorios agro-workspace. No se requieren servicios externos.

## Estado final y mantenimiento

- Implementado: núcleo, esquema, seis ámbitos/tipos, captura y estados, deduplicación,
  recuperación acotada con condiciones, conflictos, evidencia/vigencia, integridad,
  control concurrente, perfiles, transferencia, métricas y evolución por propuestas.
- Probado: mecanismos y regresiones automatizadas; integración local CLI/bootstrap,
  persistencia entre procesos y conservación de continuidad al regenerar configuración.
- Pendiente de validación: sesiones autenticadas por cliente, eficacia longitudinal,
  pruebas de usuarios, otros sistemas operativos y ejecución con Python 3.11.
- No disponible como capacidad automática: comprensión semántica, clasificación/redacción
  por LLM, verificación de vigencia externa, medición real de tokens/costos y pruebas físicas.
- Requiere autorización humana concreta: aprobación de reglas/decisiones, revisión de
  transferencia pública, recuperación de desastre y cambios estructurales/críticos futuros.

Revisión bajo demanda: audit → inspeccionar evidencia/relaciones → investigar → validar
→ aprobar si corresponde → deprecar/reemplazar con motivo. Resguardar snapshots privados,
no borrar historial y detenerse al alcanzar el presupuesto. No hay datos previos a migrar;
versiones de esquema desconocidas se rechazan hasta tener una migración probada con backup.
La próxima validación útil es una tarea real con agente y criterios de aceptación
registrados, para comparar recurrencias/calidad bajo condiciones equivalentes.
