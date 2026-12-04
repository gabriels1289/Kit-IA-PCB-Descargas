# Plan y cierre de la evaluación

El objetivo es recomendar cambios según rendimiento, esfuerzo del usuario y
corrección del resultado. Este cierre no equivale a publicar una versión ni a
demostrar funcionamiento eléctrico. Se conserva el inventario histórico de
trece frentes; los siguientes cinco bloques agrupan la evidencia que falta para
tomar decisiones, sin convertir cada hipótesis nueva en otra tarea obligatoria.
Un bloque de evaluación puede cerrarse con «no adoptar» y defectos documentados.
Corregirlos pertenece a la implementación posterior y requiere comprobar el
cambio concreto; no se repiten variantes indefinidamente hasta obtener un éxito.

| Bloque | Cierre esperado | Estado actual |
| --- | --- | --- |
| 1. Tareas de agente en diseños existentes | Inventario jerárquico completo contrastado con KiCad; edición documental por candidato; recuperación ante un plan desactualizado sin perder cambios externos. Medir tiempo, llamadas, errores y resultado, separando restricciones del entorno. | Cerrado para el alcance declarado: seis lecturas y E1/R1 documentadas. No demuestra edición eléctrica ni control directo MCP/GUI. |
| 2. Entrevista y continuidad | Comparar actuales/candidatas en extensión, preguntas, avance delegado y atribución de propuestas; comprobar una candidata integrada y decidir adoptar, corregir o descartar. | Evaluación cerrada para dos variantes y el escenario probado: ocho respuestas adicionales y tres turnos instalados. No adoptar v2 completa; objetivos de cambios acotados documentados. |
| 3. Contexto y memoria | Casos con dato vigente, dato obsoleto y conflicto; medir recuperación útil y decisión final. Para una optimización de índices, comprobar que la información necesaria sigue disponible. | Cerrado para seis casos sintéticos: repetición ciega r3 con 12/12 respuestas correctas, fuente vigente y conflictos reconocidos. Con/sin memoria igual calidad; 35/42 llamadas y 126,98/122,16 s. Sin ventaja causal o longitudinal demostrada. |
| 4. Resultado completo para fabricar | Un caso acotado con esquema, PCB, BOM y exportaciones; netlist/ERC/DRC, revisión visual y coherencia de archivos/piezas. Informar lo no verificado sin prometer funcionamiento físico. | Evaluado en sesión autónoma r2: candidato en 458,27 s, cero ERC/DRC/paridad, BOM/posiciones/hashes correctos. Todas las capas/PDF revisadas por evaluador; anotación de corriente inconsistente y tolerancias mecánicas sin resolver. No aprobado para fabricar. |
| 5. Decisiones y cierre | Tabla final conservar/cambiar/descartar/posponer, con evidencia, riesgos y aceptación de cada cambio; pendientes externos explícitos. Propuestas concretas y reversibles antes de incorporar cambios. | Decisiones cerradas con límites en matriz e informe final. Candidata acotada de cierre/procedencia preparada; validación instalada rechazada por revisión automática por alcance del permiso de envío externo. Sin adopción activa, migración ni versión nueva. |

## Qué depende de un entorno o persona que no puede simularse

- Uso con una persona principiante: necesario para afirmar facilidad de uso
  observada en personas. Las conversaciones de prueba sólo miden conducta y
  esfuerzo estimado del agente.
- Otros clientes y sistemas: requieren sesiones y entornos reales disponibles.
  La evidencia Windows/Claude no se extrapola a macOS, Linux o todos los clientes.
- Ensayo eléctrico: requiere hardware y mediciones. Netlist, ERC, DRC y revisión
  visual no lo reemplazan.

Estas limitaciones pueden quedar documentadas al terminar la evaluación técnica;
no obligan a prometer soporte o funcionamiento que no se comprobó.

## Después de evaluar

Implementar sólo los cambios justificados, comprobar sus criterios y actualizar
la documentación. Una publicación es otra etapa: versión/README/HTML/ZIP y
manifiesto coherentes, instalación desde el ZIP, licencia resuelta por el autor.
No se crea commit ni se publica por terminar la investigación.

Informes: [evaluación de producto](2026-10-27-product-evaluation.md),
[rendimiento](2026-10-26-performance-evaluation.md) y
[estado de decisiones](2026-10-26-decision-status.md).

Cierres del bloque 1: [lectura jerárquica](2026-10-27-hierarchical-reading.md)
y [edición/recuperación](2026-10-27-agent-editing.md). El defecto inicial del
oráculo de símbolos se conserva con su corrección; no se atribuye al kit.

Cierre del bloque 2: [texto v2](2026-10-27-conversation-v2.md) y
[flujo integrado](2026-10-27-installed-conversation-v2.md). Esta continuación
completó 19 ejecuciones de agente: seis lecturas, dos ediciones, ocho respuestas
controladas y tres turnos instalados. La continuación autorizada añadió doce
sesiones válidas de memoria y una de fabricación. Los cinco bloques quedan
documentados para este alcance en el [cierre](2026-10-27-evaluation-closeout.md).
La implementación posterior necesita comprobar el cambio concreto; publicar
una versión sigue siendo una etapa separada.

Última continuidad: [handoff](2026-10-27-HANDOFF.md),
[memoria válida e historial invalidado](2026-10-27-memory-evaluation.md),
[fabricación autónoma y offline](2026-10-27-manufacturing-evaluation.md) y
[matriz de decisiones](2026-10-27-decision-matrix-draft.md). La autorización
explícita permitió terminar memoria/fabricación. La nueva prueba de cierre y
procedencia sigue pendiente de autorización específica tras rechazo automático;
la candidata aún no se incorpora a las reglas activas.
