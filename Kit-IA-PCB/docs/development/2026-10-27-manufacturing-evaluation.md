# Fabricación: candidato autónomo comprobado, con defectos y límites abiertos

**Estado actual:** bloque 4 evaluado en una sesión autónoma válida r2, además
del fixture offline separado. El agente produjo PCB y paquete estructuralmente
coherentes; revisión independiente completa de capas/PDF encontró una anotación
numérica inconsistente. Ajuste mecánico y ensayo físico no aprobados. Las
secciones anteriores a «Resultado autónomo r2» conservan el historial.

## Dos resultados distintos

1. **Agente:** tarea cerrada para completar esquema, PCB, BOM y candidato con
   `claude-opus-5-5`. El cliente agotó cuota tras 143,20 s; no había PCB ni paquete.
   Dejó un generador de esquema aún sin ejecutar. Es una interrupción del servicio,
   no una prueba de incapacidad del kit ni una tarea aprobada. `is_error: true`
   prevalece sobre el engañoso `subtype: success` del resultado CLI.
2. **Evaluador:** se conservó intacta esa carpeta `product` y se creó otra,
   `offline-product`. Tras inspeccionar el generador parcial, el evaluador preparó
   la PCB y corrigió el fixture. Esto prueba mecanismos locales de KiCad/exportación;
   **no cuenta como diseño autónomo terminado por el agente**.

Todo queda en `.kit-cache/product-evaluation-20261027/manufacturing-candidate`.
No hubo envío, pedido, correo ni elección real de proveedor. `projectApproved`
representa una precondición sintética declarada del ensayo, no consentimiento
humano; el perfil y notas lo dicen expresamente.

## Fixture y comprobaciones

Indicador de 5 V exactos, ambiente 25 °C, tres componentes THT, placa de
40 × 25 mm y 1,6 mm de espesor, dos capas, pistas/separación de 0,3 mm y
regla cobre/borde de 0,5 mm. J1.1 alimenta R1; R1 va al ánodo D1.2;
D1.1 vuelve a J1.2. Es un fixture, no un producto USB completo.

- KiCad 10.0.6: cero hallazgos ERC, DRC, desconexiones y paridad, sin cambiar
  severidades ni añadir exclusiones para obtener aprobación.
- Netlist y pcbnew: tres referencias y redes/polaridad correctas, MPN y fabricantes
  concordantes, tamaño/capas/espesor/pistas acordes con el escenario.
- BOM: D1/J1/R1, una unidad de cada uno por placa; coinciden MPN y huellas.
- Posiciones: las tres referencias y coordenadas coinciden con origen auxiliar
  (50,50), con inversión de Y en el CSV. Son piezas THT para montaje manual;
  el CSV no certifica orientación de una máquina.
- Último candidato: 27 archivos declarados más manifiesto; hashes de carpeta
  y ZIP coinciden, sin nombres sobrantes y con el mismo manifiesto en el ZIP.
  Generación final 6,25 s, incluida nueva comprobación; una sola pasada, sin LLM.

Último ZIP local: `offline-product/releases/20261027T170529810389Z-candidate.zip`.
SHA-256: `450aca39c55153a76a38e0242b331abec5e613618bbd676db6291d21432a31e1`.
El candidato anterior se conserva como historial y no es el revisado después
de la corrección visual. El estado sigue siendo `candidate-not-sent`.

## Revisión visual y defecto encontrado

El esquema inicial pasaba netlist/ERC, pero su exportación SVG tenía los cables
con `stroke:none`. [Antes](assets/2026-10-27-manufacturing/schematic-before-width-fix.png).
Al fijar explícitamente el grosor de los cables del fixture en 0,1524 mm se
hicieron visibles. No se atribuye una causa general al exportador a partir de
este caso. Se repitió release por haber cambiado la fuente.

Se inspeccionaron el [esquema corregido](assets/2026-10-27-manufacturing/schematic.png),
la [PCB](assets/2026-10-27-manufacturing/board.png) y la
[superposición de cobre/contorno/taladros reales](assets/2026-10-27-manufacturing/copper-drill.png).
Se ven seis taladros alineados con pads, contorno rectangular, rutas separadas,
referencias y polaridad legibles. No se usa el render para afirmar un mínimo
dimensional: para eso están las comprobaciones de KiCad y las coordenadas.

El lector SVG de Gerber del ensayo sólo admite los trazos/aperturas lineales
de este fixture y rechaza arcos/macros/regiones; no es un visor general ni una
comprobación DFM certificada. No se revisaron todas las capas por un visor Gerber
independiente ni cada página PDF renderizada. Esos límites quedan pendientes.

## Piezas y límites de fabricación

| Referencia | Pieza / fuente primaria | Resultado y límite |
| --- | --- | --- |
| D1 | [Kingbright WP7113ID](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113ID.pdf) | LED rojo de 5 mm; la revisión vigente indica Vf típica 1,9 V y máxima 2,3 V a 10 mA. El generador parcial tenía otro dato y se corrigió en la copia del evaluador. No hay mínimo de Vf garantizado utilizado en el cálculo. |
| R1 | [Vishay MRS25](https://www.vishay.com/docs/28724/mrs16m25.pdf) | MRS25000C3300FCT00: 330 Ω, 1 %, familia DIN0207 de 0,6 W a 70 °C; no se verifican stock/precio ni disponibilidad de pequeñas cantidades. |
| J1 | [Samtec TSW-102-07-G-S](https://www.samtec.com/products/tsw-102-07-g-s), [catálogo](https://suddendocs.samtec.com/catalog_english/tsw_th.pdf) | Dos pines a 2,54 mm. La recomendación de taladro 1,02 ±0,03 mm requiere revisión frente a la huella genérica de 1,0 mm. No se aprueba el ajuste mecánico. |

Con R mínima 326,7 Ω, 5 V exactos y sólo el límite conservador Vf ≥0:
I ≤15,31 mA y P en R ≤76,53 mW. Es un cálculo acotado a esas hipótesis y
temperatura; no una medición ni garantía de funcionamiento del montaje.

La [página oficial de capacidades JLCPCB](https://jlcpcb.com/capabilities/Capabilities)
consultada da tolerancia ordinaria de taladro pasante +0,13/−0,08 mm. No es la
misma banda que la recomendación del conector. Se debe resolver esa combinación
antes de un pedido real. Cero DRC y un ZIP íntegro no resuelven tolerancias ni
aceptación de un proveedor.

## Estado del bloque 4

La cadena determinista generó un candidato coherente en el alcance comprobado.
La tarea autónoma de agente, revisión completa de capas/PDF y ajuste mecánico
siguen pendientes. No se cierra el bloque como éxito de producto completo.
Conservar checks, manifiesto y revisión visual; no anunciar fabricación lista.

Arneses: `manufacturing_workflow.py`, `inspect_manufacturing.py`,
`offline_board_fixture.py` y `render_fixture_gerbers.py`, en `tests/evaluation`.
El generador offline pertenece al evaluador, no a las herramientas distribuidas
del producto. Los informes de referencia están en `offline-oracle` y los del
agente interrumpido en `oracle` y `results.json`, sin mezclarlos.

## Continuación local de 2026-10-27

Se conservó el último candidato sin regenerarlo. Un inventario local confirma
los siete Gerber esperados (F/B cobre, máscara y serigrafía, más contorno),
los dos taladros y los tres PDF del paquete. Los archivos PDF tienen cabecera
PDF 1.5 y los Gerber no están vacíos, pero estas comprobaciones **no son**
revisión visual de todas las capas ni de las páginas PDF. No había renderizador
PDF local disponible; el render Gerber acotado de este ensayo tampoco cubre
máscara y serigrafía. La revisión visual restante permanece pendiente.

La huella J1 usa taladro nominal de 1,0 mm. Con la tolerancia ordinaria citada
del proveedor, su intervalo hipotético es 0,92–1,13 mm; no queda contenido
en la recomendación 0,99–1,05 mm de Samtec. Esto no demuestra un fallo físico,
pero impide afirmar ajuste mecánico aprobado. Requiere decidir una especificación
de agujero terminado y obtener confirmación del fabricante antes de un pedido.

No se repitió la tarea autónoma del agente: la revisión automática rechazó la
ejecución externa del arnés de memoria por exposición de contenido del repositorio
al cliente Claude, y el arnés de fabricación enviaría además referencias y el
esquema. La evidencia offline sigue atribuida sólo al evaluador. No se envió,
publicó ni encargó el candidato.

## Revisión visual completa del candidato offline

Tras la autorización explícita para los ensayos externos, se inició una nueva
sesión autónoma en `manufacturing-candidate-r2`, sin tocar el fixture offline.
En paralelo se resolvió la falta de visor mediante dependencias locales sólo
de evaluación: Gerbonara 1.4.0, PDFium/pypdfium2 4.30.0 y Chrome headless.
No se añadieron dependencias al kit distribuido.

Se renderizaron y abrieron las tres páginas PDF: esquema, mapa PTH y mapa
NPTH. El esquema muestra los cables corregidos, pines y anotaciones; el mapa
PTH muestra seis agujeros (dos de 0,8, dos de 0,9 y dos de 1,0 mm), y el NPTH
queda vacío, coherente con el diseño. Se revisaron las siete capas Gerber
individuales, taladros y vistas superpuestas: aperturas de máscara alineadas
con pads, cobre/contorno coherentes, referencias y polaridad visibles, serigrafía
inferior vacía. No se encontró otro defecto visual en este alcance.

Evidencia: [capas y superposiciones](assets/2026-10-27-manufacturing/offline-gerber-layers.png),
[esquema PDF renderizado](assets/2026-10-27-manufacturing/offline-schematic-page-1.png),
[mapa PTH](assets/2026-10-27-manufacturing/offline-indicator-PTH-drl_map-page-1.png)
y [mapa NPTH](assets/2026-10-27-manufacturing/offline-indicator-NPTH-drl_map-page-1.png).
El informe `offline-visual-final/render-report.json` comprueba los hashes de
todas las fuentes antes/después: no cambiaron. `visual-review.json` registra
la revisión y límites. Los intentos anteriores del visor se conservan y no se
usan para aprobar la vista compuesta: hubo incompatibilidad de context manager
PDFium, namespace SVG y orientación Y, corregidos en el arnés del evaluador.

Gerbonara avisó de `G90` posterior al encabezado Excellon y de ausencia de pasta;
interpretó los seis taladros concordantes con pcbnew y los mapas. La pasta no
forma parte de este montaje THT manual. Estas observaciones no certifican
aceptación del proveedor. La revisión de capas/PDF offline queda cerrada;
la tolerancia mecánica J1 y la verificación física siguen sin aprobar.

## Resultado autónomo r2

Tras autorización explícita se completó una única sesión nueva de
`claude-opus-5-5` en `manufacturing-candidate-r2`. Terminó correctamente en
**458,27 s**, 50 llamadas, 3 errores recuperados (dos comandos de shell
denegados y un check inicial con hallazgos), 31.411 tokens de salida y
4.354.631 de entrada acumulada con caché. El límite estimado del arnés era
6 USD; estas métricas no son un importe facturado. Se mantuvieron intactos
los scripts del kit. Usó ocho llamadas MCP (huellas, pines y exportación 3D),
además de Python/pcbnew, KiCad CLI y herramientas nativas. Abrió dos renders
3D; reconoció que no había revisado Gerbers ni PDF.

La comprobación independiente devolvió cero ERC, DRC, desconexiones y paridad.
PCB de dos capas, 1,6 mm, pistas de 0,5 mm, tres piezas/redes correctas y MPN,
fabricantes y BOM concordantes. El primer oráculo marcó `size40x25: false`
porque comparó la caja del contorno con el grosor del trazo (40,1 × 25,1 mm)
y una tolerancia flotante. Se conservó `structural-review.json`; la corrección
`structural-review-centerline-v2.json` mide los cuatro segmentos cerrados por
línea central: **40 × 25 mm**, sin cambiar la PCB. El defecto pertenece al
evaluador, no al diseño.

La auditoría de paquete verifica exactamente 27 archivos declarados más
manifiesto, sin nombres extra o duplicados en el ZIP, hashes de carpeta/ZIP,
fuentes aún vigentes y posiciones/rotación/lado contra pcbnew. Origen auxiliar
(100,125); las tres posiciones concuerdan con X relativa e inversión de Y.
La convención del CSV no certifica orientación de una máquina de montaje.

Candidato: `product/releases/20261027T174626246465Z-candidate.zip`.
SHA-256: `f12eab2cf647bca7a14e318926e1e78c46417a4c33cb35dd22f8bc939e0ee0ca`.
Se conserva intacto, estado `candidate-not-sent`. Evidencia independiente en
`oracle/check.stdout.txt`, `structural-review-centerline-v2.json`,
`package-audit.json` y `visual-review/` dentro de la salida r2.

El evaluador abrió las siete capas Gerber, los dos taladros, ambas vistas
superpuestas y las tres páginas PDF. Referencias, A/K, +5V/GND y texto inferior
son legibles; seis taladros y máscara alineados con pads, NPTH vacío. Capturas:
[capas](assets/2026-10-27-manufacturing/agent-r2-gerber-layers.png),
[esquema](assets/2026-10-27-manufacturing/agent-r2-schematic-page-1.png),
[PTH](assets/2026-10-27-manufacturing/agent-r2-indicator-PTH-drl_map-page-1.png),
[NPTH](assets/2026-10-27-manufacturing/agent-r2-indicator-NPTH-drl_map-page-1.png).

### Defectos y límites que impiden declarar fabricación lista

- El esquema/PDF anota **15,2 mA** como peor caso usando R nominal de 330 Ω.
  Con R mínima de 326,7 Ω y Vf ≥0, la cota es **15,31 mA**. `REVIEW.md`
  sí usa la tolerancia y redondea a 15,3 mA: los documentos no son coherentes.
  No se corrigió el resultado para mejorar artificialmente su puntuación.
- El agente identificó la tolerancia J1, pero no la resolvió. Proponer sólo
  otro nominal de taladro tampoco garantiza la banda de Samtec con la
  tolerancia ordinaria del proveedor. Falta especificación de agujero terminado
  y confirmación de capacidad. También dejó sin comprobar las dimensiones
  mecánicas de patas de D1/R1 y la correspondencia física del cátodo en datasheet.
- La PCB era nueva, pero el esquema ya existía y fue reescrito directamente
  sin `pcb_edit.py`. Hubo copia, hashes y relectura/check, pero esto no demuestra
  cumplimiento de la puerta preparada para editar fuentes existentes.
- No completó alternativas de fabricación, datos eléctricos de datasheet ni
  prueba física; lo declaró. No se añadieron exclusiones DRC y el rastro no
  muestra cambios de severidad para ocultar hallazgos.

**Decisión del bloque 4:** conservar la cadena de checks, candidato y hashes.
Se comprobó capacidad autónoma para producir un candidato estructuralmente
correcto en este caso mínimo. El resultado de ingeniería es parcial, con
revisión adicional necesaria: no se adopta la conclusión «listo para fabricar».
La revisión visual independiente detectó un defecto documental que el control
estructural no ve. No se repite la generación hasta obtener un resultado
perfecto ni se atribuyen al agente las correcciones del fixture offline.
