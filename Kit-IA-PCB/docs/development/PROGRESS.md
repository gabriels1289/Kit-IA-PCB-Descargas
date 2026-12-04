# Continuidad del kit

**Última tarea (2026-12-04):** [inicio guiado y aprendizajes de revisión](2026-12-04-onboarding.md).
Versión 1.8.0: guía con capturas reales para Codex/Claude, CLI/extensión/escritorio/web,
instalación opcional de VS Code/extensiones/Git con aceptación, catálogo de herramientas
y corrección de candidatos KiCad en subcarpetas. Límites y validación en el cierre.
Siguiente trabajo: ensayar instalación por winget en una máquina limpia y conexiones
autenticadas desde escritorio/web antes de ampliar las afirmaciones de compatibilidad.

**Referencia anterior (2026-10-28):** [etapas validadas, LCSC, EasyEDA y 1:1](2026-10-28-stages-lcsc-cad.md):
reglas y `stages.py` implementados, 89 pruebas pasan; BOM con columna LCSC y posiciones
comprobadas con kicad-cli real en `.kit-cache/stages-lcsc-20261028`. EasyEDA no se
incorpora; se mantiene un kit por proyecto. Reglas sin ensayar con agente instalado.

**Punto de reanudación:** [handoff completo 2026-10-27](2026-10-27-HANDOFF.md).
[Memoria](2026-10-27-memory-evaluation.md): doce sesiones ciegas válidas con
12/12 respuestas correctas. Con/sin memoria: 35/42 llamadas y 126,98/122,16 s;
igual calidad final, sin ahorro de tiempo demostrado. Rondas inválidas conservadas.
[Fabricación](2026-10-27-manufacturing-evaluation.md): agente r2 completó candidato
en 458,27 s; cero ERC/DRC/paridad, BOM/posiciones/hashes coherentes. Capas/PDF
revisados por evaluador; nota de corriente inconsistente y ajuste mecánico
pendiente. Fixture offline separado e intacto, con revisión visual completada.
[Matriz](2026-10-27-decision-matrix-draft.md) e
[informe de cierre](2026-10-27-evaluation-closeout.md): decisiones cerradas para
el alcance probado. Candidata acotada de cierre/procedencia preparada, sin
adoptar; tras autorización explícita posterior se ejecuta su
[prueba instalada](2026-10-27-close-provenance.md). Instalación correcta en
195,77 s; respuestas y aceptación aún en evaluación. El rechazo automático
anterior se conserva como historial, sin bloquear este ensayo autorizado.

**Prioridad vigente del usuario:** rendimiento, experiencia y corrección de las
soluciones para decidir cambios. La robustez sólo se modifica cuando bloquea
esa evaluación o cuando aparece un defecto demostrado.
[Plan y cierre](2026-10-27-evaluation-close-plan.md): cinco bloques documentados
con criterios concretos; separar evaluación, implementación y publicación.
[Lectura jerárquica cerrada](2026-10-27-hierarchical-reading.md): seis sesiones,
71 componentes físicos/71 huellas/95 redes correctos; MCP completo más rápido
en esta muestra. Puntuación de símbolos corregida con trazabilidad del oráculo.
[Edición y recuperación por agente](2026-10-27-agent-editing.md): E1 en 52,11 s
y R1 en 73,58 s; candidato aplicado, cambio externo conservado y 12 hallazgos
previos sin nuevos. Fricción de comandos registrada; MCP/GUI directos no cubiertos.
[Conversación v2](2026-10-27-conversation-v2.md): ocho respuestas adicionales;
inicio más breve y avance delegado, con defectos técnicos/densidad aún presentes.
[Prueba integrada v2](2026-10-27-installed-conversation-v2.md) completada:
procedencia conservada, menos texto pero sin mejora de tiempo; cierres repetidos
y afirmaciones técnicas todavía inadecuadas. No adoptar v2 completa.
Bloques 1 y 2 evaluados con 19 ejecuciones en la continuación anterior; esta
continuación añadió doce de memoria y una de fabricación, sin repetir las válidas.
[Evaluación de producto 2026-10-27](2026-10-27-product-evaluation.md): 22 respuestas
controladas, flujo instalado de tres turnos y comparación de entrevista con/sin
MCP; decisiones basadas en tiempos, esfuerzo y corrección, con límites explícitos.
También seis inventarios y cuatro esquemas verificados por KiCad; las conexiones
pasaron, pero la revisión visual detectó solapamientos incluso con ERC sin avisos.
[Rendimiento medido](2026-10-26-performance-evaluation.md): 24 preflights,
sin cambios y con cambios de documentación/código en dos tamaños de corpus.

[Estado de decisiones 2026-10-26](2026-10-26-decision-status.md): evidencia,
recomendaciones provisionales y dependencias que faltan antes de migrar MCP,
cambiar perfiles o entregar una versión.

[Recuperación de edición 2026-10-26](2026-10-26-edit-recovery.md): todos los
respaldos se comprueban antes de restaurar; el resultado se verifica por hash.
[Reanudación de instalación 2026-10-26](2026-10-26-installation-recovery.md):
fallo real de uv con caché vacía, reanudación desde caché, `verify` correcto y
configuración personal conservada; smoke explica timeouts antes vacíos.
[Auditoría de perfil de lectura](2026-10-26-readonly-audit.md): 36 funciones
revisadas de forma acotada; pendientes confinamiento de rutas, efectos auxiliares
y frontera de integración antes de distribuir el perfil.
[Concurrencia de instalación](2026-10-26-installation-concurrency.md): hashes
de entradas y lock evitan aplicar un plan anterior a una edición del usuario
o a otra instalación; probado con dos procesos y en instalación normal.
[Escritura de instalación fallida](2026-10-26-installation-write-recovery.md):
puntos de recuperación del manifiesto conservan la procedencia de los archivos
completados y permiten reanudar tras una denegación de escritura.
Suite final de esta ronda: 87 pruebas aprobadas; cambios aún sin publicar.

Historial de continuación: un timeout de memoria y un rechazo automático
precedieron a la autorización explícita y las trece sesiones válidas actuales.
No usar el timeout ni las respuestas contaminadas como calidad del agente.
La matriz cierra conservar/cambiar/descartar/posponer; no hubo publicación,
pedido, envío de paquetes ni cambio de versión.

Instalación asistida pendiente de publicación: [auditoría y roadmap 2026-10-23](2026-10-23-installation-audit.md).
Seguimiento: [comparación MCP y prueba completa en copia](2026-10-23-mcp-comparison.md).
Primer [corpus de lectura MCP](2026-10-23-mcp-read-benchmark.md): dos demos,
KiCad CLI como referencia, DRC conciliado por `--refill-zones` y lectura de
símbolos de Pro pendiente.
[Revisión transversal](2026-10-23-cross-layer-review.md): instalación,
configuración, reglas, memoria, validación y distribución; `verify` detecta
configuración administrada desincronizada.
Cuatro pruebas adicionales en copias confirmaron deriva, reparación de archivos,
fallback del hook y rechazo de un diseño con hallazgos. Se corrigió el límite
de snapshot que impedía comprobar placas de más de 2 MiB; validado con KiCad.
[Validación de clientes](2026-10-23-client-validation.md): CLI de Codex y
Claude detectadas, comandos de hook probados, conexión real pendiente de
confianza/aprobación dentro de cada aplicación.
[Inventario de evolución](2026-10-23-evolution-backlog.md): trece brechas conocidas
de instalación, clientes, reglas, memoria, edición KiCad, MCP y entrega, con seis
rondas de validación y criterios de cierre.
[Edición KiCad preparada](2026-10-23-pcb-edit-closeout.md): primera puerta local
para reemplazos de archivos con hashes, copia, check y restauración condicionada;
escrituras directas del MCP y GUI todavía quedan fuera del control.
[Comparación KiCad antes/después](2026-10-24-pcb-edit-comparison.md): hallazgos
previos admitidos si son reproducibles; una demo pequeña pasó y otra grande
mostró DRC variable incluso sin cambios, por lo que se detiene antes de escribir.
[Reproducción Graphify](2026-10-24-graphify-reproduction.md): una copia nueva
reemplazó el índice existente; la ACL del archivo que falló no pudo leerse.
[Perfil MCP de lectura](2026-10-24-kicad-readonly-profile.md): envoltorio aislado
de 36 herramientas; rechazó `place_component` y conservó hashes, pendiente
comparación de tareas antes de alterar los adaptadores distribuidos.
[Corpus de tareas de agente](2026-10-24-agent-task-corpus.md): rúbrica fijada y
línea base local en demo pequeña para MCP actual, perfil de lectura y Pro;
sesiones comparables de agente aún pendientes.
[Instalación desde ZIP de prueba](2026-10-24-zip-install-validation.md): exportación
en copia, instalación nueva, `verify`/smoke correctos, segunda aplicación sin
cambios y sin Git; no es una versión publicada.
[Resumen ERC/DRC](2026-10-24-kicad-check-summary.md): `pcb.py check` devuelve
recuentos acotados y conserva informes completos con hash; la respuesta MCP
directa continúa como evaluación separada.
[Disponibilidad de plataformas](2026-10-24-platform-availability.md): Windows
probado; sin Linux/macOS de producto accesibles localmente ni sesiones de los
clientes restantes verificadas.
`install.py` y prompt raíz incorporados; pruebas locales en copia aislada y suite del kit.
La instalación completa pasó en Windows tras corregir el primer build; faltan sesiones
de cliente y plataformas adicionales. Mantener cambios en «Sin publicar» hasta entrega.

Versión 1.4.0 — UAMES: [cierre 2026-10-16](2026-10-16-uames-closeout.md).
Memoria local verificable, integración en entradas/hooks existentes, aislamiento y
transferencia explícita. Guía: [UAMES](../uames.md). Auditoría y evidencias de pruebas
en el cierre. Pendientes sesiones autenticadas por cliente y evaluación longitudinal.
No interpretar métricas de recuperación como eficacia demostrada del agente.

Preferencia Git y limpieza del historial: [cierre 2026-10-11](2026-10-11-git-attribution.md).
Sin atribución de IA en commits; no inicializar ni crear commits sin pedido del usuario.

Versión 1.3.1 implementada. Cierre actual: [onboarding 2026-10-11](2026-10-11-onboarding.md).
Guía desde cero, ayuda voluntaria de instalación y bienvenida adaptada a nuevos productos.
29 pruebas aprobadas y comprobación del iniciador en copia aislada bajo .kit-cache.
Pendiente: evaluación con una persona principiante y sesiones autenticadas reales.
Versión 1.3.0: [cierre 2026-10-11](2026-10-11-closeout.md).
Selector de CLI en Windows y guía de instalación/inicio para principiantes.
Versión anterior: [1.2.0](2026-10-10-closeout.md).
Historial de versiones incorporado en 1.1.1: [changelog 2026-10-08](2026-10-08-changelog.md).
Ampliación de clientes y preflight: [1.1.0](2026-10-08-closeout.md).
Creación inicial: [2026-10-07](2026-10-07-closeout.md).
Fuente reusable; no inicializar la carpeta Proyectos ni importar decisiones de las demos.
Mantener versiones fijadas y validar cambios de scripts con pruebas de comportamiento.
Mantener el [historial de versiones](../../CHANGELOG.md) y regenerar HTML/ZIP al entregar.
Siguiente uso: copiar el ZIP limpio a un producto e iniciar la entrevista con el usuario.
Validados preflight automático por prompt, lectores/MCP abiertos y HTML responsive.
Repositorio Git local desde 1.2.0, sin remoto: publicarlo es decisión del autor.
Pendiente fuera de este entorno: sesiones autenticadas en las aplicaciones y KiCad macOS/Linux.
