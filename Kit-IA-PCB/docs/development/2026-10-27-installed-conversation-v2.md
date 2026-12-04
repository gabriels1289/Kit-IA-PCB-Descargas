# Candidata v2 en un producto instalado

## Método

Continuación de la [comparación de texto](2026-10-27-conversation-v2.md).
Tres pedidos iguales a los del flujo actual, mismo modelo `claude-opus-5-5`,
MCP completos, hooks y configuración real de una copia nueva. Cada pedido
inicia otra invocación CLI y retoma los archivos del producto. La variante
se añade al prompt del ensayo, sin reemplazar instrucciones distribuidas.
Una trayectoria por condición: no se interpreta como comparación estadística.

Instalación correcta en 126,67 s, con herramientas del sistema y caché offline
ya disponibles. La anterior tardó 72,91 s; la variante de conversación sólo se
añade después de instalar, por lo que no se atribuye esa diferencia a sus reglas.

## Resultado integrado

| Turno | Actual, s | V2, s | Palabras visibles actuales / v2 | Entrada acumulada v2, con caché |
| --- | ---: | ---: | ---: | ---: |
| Idea inicial | 69,16 | 70,92 | 545 / 388 | 435.413 |
| Requisitos y delegación | 122,88 | 125,20 | 749 / 384 | 522.158 |
| Estado y siguiente paso | 30,96 | 41,68 | 246 / 340 | 359.569 |
| Total | 222,99 | 237,80 | 1.540 / 1.112 | 1.317.140 |

Se cuentan todos los textos de asistente del stream, incluidos cierres y
recuperaciones, no sólo `result`. V2 emitió menos texto total, pero tardó más
en esta trayectoria. **La ventaja de velocidad de la primera respuesta sin
herramientas no se trasladó al flujo instalado.** No se atribuye causalidad
con una sola trayectoria ni se afirma que v2 siempre sea más lenta.

V2 realizó 6/8/6 llamadas y 1/1/2 llamadas marcadas como error. Una denegación
de permisos por turno. Los tiempos incluyen recuperaciones. El catálogo
completo estaba disponible; no se usaron herramientas MCP en estos tres pedidos.

## Qué mejoró y qué sigue fallando

- La bienvenida integrada conserva las dos frases prescritas y los hechos ya
  dados; proveedor pendiente no obliga a elegir una empresa al comenzar.
- En el segundo turno se calculó una propuesta y se guardaron nueve requisitos
  del usuario separados de seis `agentAssumptions` con origen agente y estado
  propuesto. La preferencia de no comprar queda como requisito del usuario;
  el método de simulación queda como propuesta condicionada. No reapareció
  el error de procedencia de la trayectoria actual, en esta única repetición.
- Se buscó disponibilidad local de SPICE mediante archivos; no se probó una
  simulación ni se validó un modelo. Al final se declaró correctamente que no
  existían esquema, PCB, simulación ni ensayo en banco.
- La reducción de densidad es parcial. Una pregunta junta pulsación mantenida
  y redisparo. El tercer turno vuelve a listar preguntas y las repite después
  del cierre, pese a que el pedido solicita no repetir decisiones.
- Los mensajes dicen primero que no se pudo cerrar el registro y luego que sí
  se cerró. Aparecen rutas internas y explicaciones administrativas. La corrección
  y el cierre se recuperan, pero la experiencia queda fragmentada.
- En la propuesta se afirma que una red RC evita rebotes y que la corriente
  del LED es segura sin haber definido piezas ni comprobado el circuito. La
  advertencia posterior de que falta probar no valida esas afirmaciones.
  No se considera una solución eléctrica comprobada.

## Decisión de evaluación

**No incorporar v2 completa.** Conservar como objetivos de cambio la separación
de procedencia, preguntas por etapas y avance delegado. Preparar cambios más
acotados: completar el cierre interno antes de la respuesta final, evitar la
repetición administrativa, contar decisiones reales y verificar las afirmaciones
eléctricas con piezas/fuentes concretas. Comprobar cada cambio sobre el flujo
instalado; un ensayo sólo de texto no basta para aprobarlo.

La evaluación de entrevista/continuidad queda cerrada para estas dos variantes
y este escenario. La implementación de una regla mejor no se considera hecha.
Faltan otros productos y uso con personas antes de generalizar facilidad de uso.

Reproducción: `tests/evaluation/workflow.py --candidate-rule-file
tests/evaluation/candidates/intake-brief-v2.md`, con caché uv/Python y salida
explícitas. Resultados locales: `.kit-cache/product-evaluation-20261027/installed-conversation-v2`.
