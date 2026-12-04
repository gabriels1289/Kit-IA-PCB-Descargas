# Estado de decisiones de evolución — 2026-10-26

Este documento reúne la evidencia acumulada para decidir cambios del kit.
El [inventario de trabajo](2026-10-23-evolution-backlog.md) conserva los trece
frentes y sus criterios; los cierres individuales contienen los ensayos.

La prioridad explícita del usuario es evaluar **rendimiento, experiencia de uso
y corrección de las soluciones**. Los tests de mecanismos y recuperación no
sustituyen esas medidas. Primero comparar tareas iguales, con referencia y
rúbrica fijadas; modificar el kit cuando el resultado justifique conservar,
reducir o reemplazar una parte.

| Decisión | Evidencia disponible | Recomendación actual y requisito pendiente |
| --- | --- | --- |
| Sustituir el MCP KiCad fijado | Pro falla `sch_get_symbols` en tres proyectos; ya hay seis inventarios de agente y generación de esquemas con referencia KiCad, documentados el 27 de octubre. | Mantener la dependencia fijada. La lectura reducida baja entrada acumulada, pero no fue más rápida; todavía no hay comparación completa de edición ni proyectos grandes. |
| Limitar las herramientas por defecto | Un envoltorio aislado expuso 36 herramientas, leyó fuentes y rechazó `place_component`; usa API privada. La inspección estática acotada no detectó guardados directos, pero hay rutas externas y datos auxiliares de KiCad sin confinar. | Evaluar el perfil cerrado en el corpus y resolver el confinamiento antes de incorporarlo. Cambiar el perfil puede afectar el flujo de diseño. |
| Usar una puerta para ediciones | Plan, hashes, copia, comparación exacta ERC/DRC, restauración condicionada y controles de respaldos están implementados y probados en copias. | Usar el flujo de candidatos para los reemplazos que admite. Sigue pendiente impedir o aislar las escrituras directas del MCP y comprobar GUI/IPC. |
| Declarar instalación Windows lista | ZIP de prueba, offline/reanudación, KiCad inválido, edición concurrente y escritura fallida probados. El manifiesto conserva la procedencia al reanudar. | Conservar estas pruebas como evidencia de candidato. Faltan sesiones reales de cliente y el caso de terminación entre reemplazar archivo y guardar manifiesto. |
| Declarar soporte Linux/macOS completo | Matriz de unit tests Windows/Linux; no hay entorno local de producto Linux/macOS probado. | Mantener soporte condicionado hasta instalar el ZIP y ejecutar KiCad en esos sistemas. No usar Docker Desktop interno como prueba de producto. |
| Cambiar reglas o memoria | 22 respuestas controladas y tres turnos instalados muestran entrevista extensa, permiso reiterado y una propuesta atribuida como requisito del usuario; la candidata breve reduce tiempo y extensión, pero mantiene defectos. | Ajustar y reevaluar la candidata antes de distribuirla. La utilidad longitudinal de memoria sigue sin demostrar; no ajustar recuperación por intuición. |
| Cambiar validación/fabricación | Check propio tiene informes completos y resumen acotado; el gate conserva hashes y falla ante hallazgos nuevos o informes incompletos. | Mantener evidencia por comando y versión. Pendiente candidato limpio completo con revisión visual/BOM/proveedor; ERC/DRC no demuestra funcionamiento físico. |
| Publicar una versión | Cambios registrados en «Sin publicar» y pruebas de ZIP hechas en copias. La raíz aún no define `LICENSE`. | La entrega debe actualizar versión, README/HTML, ZIP y manifiesto juntos, conservar historial y registrar la elección de licencia del autor. No hay publicación ni commit efectuados. |

## Dependencias externas conocidas

- Actualización 2026-10-27: Claude CLI autenticado completó conversaciones y
  generación de esquemas; hooks y MCP se cargaron en el flujo instalado.
  [Evaluación y límites](2026-10-27-product-evaluation.md). El bloqueo anterior
  bajo sandbox no describe ya la disponibilidad de Claude. Codex CLI se había
  encontrado sin sesión; otros clientes y reinicio en GUI siguen sin comprobar.
- Cursor, Gemini y OpenCode no aparecieron en PATH en la comprobación local;
  las extensiones pueden existir y requieren su propia validación.
- La elección de licencia pertenece al autor. Evaluar herramientas aisladas no
  la determina ni autoriza una publicación.

## Siguiente trabajo técnico

Completar la comparación de tareas y conversaciones: tiempo de preparación y
respuesta, tokens reportados por el cliente, intervenciones/preguntas necesarias,
reanudación y respuestas juzgadas contra KiCad/cálculos independientes. Comparar
reglas actuales con una variante más breve antes de modificar la entrevista.
La integración de otro perfil MCP queda subordinada al resultado de esas tareas.
Los bloqueos de cuenta o entorno no impiden documentar y continuar los demás
frentes; tampoco deben convertirse en una aprobación supuesta.

Actualización 2026-10-27: ya hay respuestas autenticadas, continuidad en tres
turnos, cálculos con referencia independiente, seis inventarios y esquemas
cotejados por netlist/ERC. El [informe de producto](2026-10-27-product-evaluation.md)
reemplaza la descripción anterior de «sin tareas de agente terminadas» para
estos casos concretos. El perfil reducido no mostró ventaja de tiempo; la
entrevista breve sí redujo tiempo y extensión en dos ensayos, pero conserva
defectos de conducta. No se adopta todavía ni se migra el MCP. La calidad visual
y la atribución de requisitos requieren evaluación además de ERC y hashes.
