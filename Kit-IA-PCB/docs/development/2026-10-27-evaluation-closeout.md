# Cierre técnico de evaluación y siguiente cambio acotado

La evaluación permite decidir qué conservar y qué no adoptar. Se completaron
los bloques pendientes de memoria y fabricación con autorización explícita
para usar Claude. No se repitieron las rondas válidas anteriores ni se usaron
las doce respuestas contaminadas de memoria. El alcance es Windows,
Claude `claude-opus-5-5` y KiCad 10.0.6; no representa usuarios principiantes
reales, otros sistemas ni verificación eléctrica física.

## Resultados que cambian la decisión

| Frente | Evidencia válida | Decisión |
| --- | --- | --- |
| Rendimiento/contexto | Preflights previos sin cambio 0,90–1,16 s; Markdown 4,93–8,25 s; código 7,50–9,95 s. No hay prueba de que recortar cobertura mantenga la información útil. | Conservar frescura; posponer cambios de cobertura hasta medir calidad de recuperación. |
| Lectura/edición | Seis inventarios jerárquicos correctos y E1/R1 con cambio externo conservado. MCP completo fue más rápido en ese corpus; los catálogos pequeños no mejoraron consistentemente latencia. | Conservar MCP fijado y edición por candidatos. No migrar por tamaño de catálogo. |
| Conversación | V2 redujo texto y mejoró procedencia en una trayectoria, sin mejora de tiempo instalada; repitió preguntas/cierres y mantuvo afirmaciones técnicas inadecuadas. | No adoptar v2 completa. Preparar una mejora pequeña de cierre y procedencia. |
| Memoria | Doce respuestas ciegas correctas, fuente vigente y conflictos reconocidos. Con/sin memoria: 35/42 llamadas, 126,98/122,16 s; igual calidad final. | Conservar opcional. No afirmar ahorro de tiempo o ampliar por beneficio supuesto. |
| Fabricación | Agente completó candidato en 458,27 s; cero ERC/DRC/paridad, BOM/posiciones/hashes correctos. Revisión independiente de capas y tres PDF detectó nota de 15,2 mA incompatible con la cota de 15,31 mA. | Conservar checks y manifiesto. Exigir concordancia de cálculos y revisión visual; el candidato no está aprobado para fabricar. |

Informes: [memoria](2026-10-27-memory-evaluation.md),
[fabricación](2026-10-27-manufacturing-evaluation.md) y
[matriz completa](2026-10-27-decision-matrix-draft.md). La matriz registra
aceptación y límites de conservar/cambiar/descartar/posponer. Se cierra la
evaluación de estas candidatas con defectos documentados; los defectos no
obligan a repetirlas hasta obtener éxito.

## Qué se implementó en esta continuación

Sólo herramientas de evaluación y documentación: visor local de todas las
capas/PDF con fuentes intactas, auditoría independiente de ZIP y posiciones,
corrección del oráculo de contorno para usar la línea central y guardado de
puntuación anterior. `workflow.py` reconoce `is_error` aunque el cliente diga
`subtype: success` y puede excluir referencias de evaluación de la copia.
Las dependencias del visor quedaron aisladas en `.kit-cache`; el kit no ganó
dependencias ni se cambiaron sus reglas activas.

Verificación: ejecución real del renderizador sobre los dos candidatos,
inspección de las imágenes, auditoría del candidato autónomo con todos los
checks correctos, compilación de arneses y `git diff --check`. No se repitió
la suite de mecanismos del kit porque no hubo cambios de runtime, instalación
o contexto distribuido. Las pruebas anteriores no se presentan como nuevas.

## Candidata concreta de implementación

Se preparó `tests/evaluation/candidates/close-provenance.md`: cerrar el registro
antes de la respuesta final mediante una invocación directa y registrar
propuestas de origen agente separadas de requisitos confirmados del usuario.
Ataca dos defectos observados sin incorporar la variante v2 completa.

Aceptación: una trayectoria instalada de tres turnos, mismo modelo/prompts y
catálogo, con referencias de evaluación fuera de la copia. Comprobar requisitos
guardados, procedencia de propuestas, cierre antes de respuesta final y ausencia
de cierres/preguntas repetidos. Medir tiempo y llamadas sin atribuir causalidad
frente a las trayectorias previas, cuya copia conservaba referencias distintas.
Si no cumple, decidir no adoptar; no encadenar variantes indefinidamente.

La revisión automática rechazó ejecutar esta nueva prueba: interpretó el permiso
concedido como específico para memoria y fabricación, y señaló que el nuevo
ensayo enviaría a Claude contenido adicional del repositorio y la regla candidata.
No se reintentó por otra vía. La candidata permanece sin validar ni incorporar.
Para ese paso hace falta autorización explícita para este tercer ensayo.

No hubo commit, cambio de versión, publicación, pedido, correo ni subida de
paquetes. El ZIP de fabricación es evidencia privada del ensayo y no una
distribución del kit. Los cambios locales anteriores se conservaron.
