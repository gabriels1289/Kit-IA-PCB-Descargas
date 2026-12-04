# Decisiones técnicas según resultados de producto

Este cierre decide qué incorporar con la evidencia disponible. Tras autorización
explícita, la repetición válida de memoria terminó con 12/12 respuestas correctas;
la sesión autónoma de fabricación se evalúa por separado del fixture offline.
Las rondas contaminadas y los intentos sin inferencia se conservan sin puntuarlos.
[Estado de continuación](2026-10-27-HANDOFF.md).

| Parte del kit | Decisión actual | Evidencia y límite | Aceptación antes de incorporar |
| --- | --- | --- | --- |
| MCP KiCad fijado | Conservar; no migrar por ahora | En lectura jerárquica completo 77,10 s, reducido 95,11 s, nativo 128,21 s; dos repeticiones. Pro falla lectura de símbolos en fixtures previos. | Otra ruta debe mejorar tareas completas sin perder exactitud ni capacidad de edición; no basta exponer menos herramientas. |
| Catálogos por tarea | Mantener como experimento | Menos entrada acumulada con catálogos pequeños; no mejora consistente de latencia. | Medir flujo instalado y calidad con tareas iguales; no anunciar ahorro facturado por tokens con caché. |
| Entrevista | Reducir densidad y preguntar por etapas, sin adoptar v2 completa | Texto más breve; flujo instalado no fue más rápido y sigue repitiendo decisiones/cierres. | Cambio acotado, decisiones reales contadas, hechos conocidos preservados y revisión de la trayectoria completa. |
| Avance delegado y procedencia | Conservar separación explícita entre requisito y propuesta; mejorar avance | V2 guardó propuestas separadas en una trayectoria, pero el caso guiado ya funcionaba con reglas actuales. | No atribuir método/piezas al usuario; avanzar lo autorizado sin confirmar otra vez lo mismo. Verificar requisitos realmente guardados. |
| Cierre de sesión | Preparar un cambio acotado de secuencia/mensajes | Aparecen primero fallos de cierre y luego confirmaciones, rutas internas y preguntas repetidas. | Cierre registrado con evidencia y una respuesta final coherente; recuperación conservada y sin mensajes contradictorios. |
| Contexto CRG/Graphify | Conservar frescura; no optimizar a ciegas | Markdown cuesta 4,93–8,25 s en preflight; no hay prueba de recuperación suficiente para retirar historial del índice. | Comparar información encontrada y decisión final, además de tiempo, antes de cambiar cobertura o actualización. |
| UAMES | Mantener opcional; no ampliar por beneficio supuesto | Doce respuestas válidas r3: calidad igual con/sin memoria, fuente vigente y conflictos reconocidos; 35/42 llamadas, 126,98/122,16 s y mayor entrada acumulada con memoria. | Conservar contraste con fuentes actuales; medir almacenes grandes y uso longitudinal antes de ampliar o afirmar ahorro. |
| Edición por candidatos | Conservar el mecanismo | E1/R1 aplicaron y recuperaron cambios preservando trabajo externo y sin hallazgos nuevos. | Mantener evidencia; no extender la conclusión a escritura directa MCP/GUI ni a cambios eléctricos no ensayados. |
| Exactitud eléctrica y fuentes | Reforzar revisión sobre resultado concreto | Cálculos cerrados correctos; propuestas abiertas incluyeron afirmaciones no verificadas. En fabricación autónoma el PDF anota 15,2 mA como peor caso, pero la cota con tolerancia es 15,31 mA. | Piezas exactas, hipótesis/rangos garantizados separados de típicos, cálculo y fuente concordantes en todos los entregables; sin prometer simulación o funcionamiento. |
| Revisión visual | Conservar y hacerla verificable en los ensayos | Hubo solapamientos y cables invisibles con ERC/netlist correctos. Se completó revisión de siete capas y tres PDF de ambos candidatos; hallazgo numérico en el autónomo. | Render legible, cables/polaridad/referencias visibles y concordancia documental; ERC no sustituye inspección. |
| Paquete de fabricación | Conservar check, manifestación de candidato y hashes | Agente r2 completó candidato en 458,27 s: cero ERC/DRC/paridad, BOM/posiciones y 27 archivos íntegros; tolerancias de taladro y datos mecánicos pendientes. | Corregir la nota de corriente con nuevo candidato y resolver ajuste mecánico antes de fabricar; no transformar integridad del ZIP en aprobación DFM o pedido autorizado. |
| EasyEDA como segundo CAD | Descartar por ahora | Sin MCP ni exportación sin interfaz oficiales; los MCP comunitarios necesitan el editor abierto. No se probó en la práctica. | Un MCP completa una tarea equivalente con exactitud y las garantías de `pcb.py check` y hashes se conservan. |
| Un kit por proyecto (1:1) | Conservar | Configuración, preflight, índices, memoria y bloqueos viven en el producto. | Aislamiento entre proyectos y versiones fijadas antes de compartir un kit. |
| CLI determinista de inventario | Preparar prototipo sólo si se prioriza después | Lectura nativa generó parsers con errores; un comando reutilizable podría reducir trabajo sin otro servidor. Beneficio aún no medido. | Mismos inventarios, jerarquía/objetos definidos y comparación instalada; no duplicar sin ganancia una capacidad ya útil. |

Los cambios de esta ronda son evaluación/documentación, no una modificación de
reglas compartidas ni una versión publicada. Los cambios de implementación de
rondas anteriores permanecen sin publicar y no deben revertirse al retomar.

## Decisión de incorporación

| Decisión | Alcance y beneficio observado | Límite y aceptación pendiente |
| --- | --- | --- |
| Conservar | MCP KiCad fijado, checks ERC/DRC, manifiesto y hashes del candidato, preflight fresco y edición por candidatos. Produjeron inventarios correctos o conservaron cambios externos en los casos medidos. | Mantener sus pruebas de regresión; no extender la conclusión a escritura GUI/MCP directa o funcionamiento físico. |
| Cambiar de forma acotada | Secuencia de cierre y mensajes de entrevista; revisión de cálculos, datos de piezas y render legible. Hay repeticiones de preguntas/cierres, afirmaciones técnicas inadecuadas y cables invisibles detectados visualmente. | Preparar diferencias reversibles por separado y medir la trayectoria instalada, los requisitos guardados y la concordancia con fuentes antes de distribuirlas. La candidata v2 completa no supera ese criterio. |
| Descartar por ahora | Migrar MCP por tamaño de catálogo y adoptar v2 completa. En las tareas comparadas no hubo mejora consistente de latencia instalada; v2 mantuvo defectos de conversación. | Sólo reabrir con tareas completas equivalentes y exactitud preservada. |
| Posponer | Optimizar cobertura de CRG/Graphify, ampliar UAMES, CLI nuevo de inventario y declarar listo el paquete para fabricar. No hay beneficio semántico/longitudinal medido ni ajuste mecánico y visual completo aprobados. | Comparación válida con fuente vigente y referencia oculta; inspección de capas/PDF, taladro terminado acordado y aceptación del fabricante para una fabricación real. |

Se preparó una candidata acotada de cierre/procedencia, con dos objetivos y
aceptación instalada concreta, sin incorporarla a reglas activas. La revisión
automática rechazó esa prueba por interpretar el permiso externo como limitado
a memoria/fabricación. Los controles implementados en rondas anteriores siguen
pendientes de entrega. [Cierre y siguiente cambio](2026-10-27-evaluation-closeout.md).
Ninguna decisión aquí autoriza publicación, pedido ni envío de paquetes.
