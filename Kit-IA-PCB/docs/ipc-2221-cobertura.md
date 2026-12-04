# IPC-2221: qué del DFM cubre el kit

Cómo se midió: se listaron 38 requisitos de diseño de IPC-2221 que afectan la fabricación, el ensamble y la
prueba (se excluye la sección 12, que es del fabricante). Cada uno vale lo mismo. No es una métrica de la industria
sino un recuento propio, útil para ver huecos.

- **V** verificado por código sobre la placa o el proyecto KiCad.
- **R** orientado por reglas del kit (lo revisa el agente o la persona), sin comprobación automática.
- **N** sin cobertura.

| Resultado | Antes | Ahora |
| --- | --- | --- |
| V verificado por código | 7 de 38 (18 %) | 13 de 38 (34 %) |
| R sólo orientado por reglas | 25 (66 %) | 21 (55 %) |
| N sin cobertura | 6 (16 %) | 4 (11 %) |

## Fabricación de la placa

| Requisito (sección) | Estado | Cómo |
| --- | --- | --- |
| Ancho de pista por corriente (6.2) | V | `ipc.py check`, ecuación |
| Ancho mínimo de pista (10.1.1) | V | límite con fuente contra regla KiCad y placa; `norm` lo carga |
| Separación por tensión (Tabla 6-1) | V | `ipc.py norm` carga la tabla con revisión y página; `check` la compara con `min_clearance` |
| Anillo anular (9.1.2, Tabla 9-2) | V | `check` |
| Fórmula de land a+2b+c (9.1.1, Tabla 9-1) | V | `norm` fija el anillo mínimo como b + c/2 según el nivel A/B/C |
| Agujero y vía mínimos (Tablas 9-3, 9-4) | V | `check` (agujero mínimo) |
| Contorno cerrado, PTH/NPTH, Gerber y taladros completos (11) | V | `pcb.py release` |
| Relación espesor/agujero ≤ 5:1 (Tabla 5-1, 9.2.8) | V | `check` mide el espesor de la placa y el agujero metalizado más chico |
| Separación entre agujeros, laminado residual 0,5 mm (9.2.7) | V | regla `min_hole_to_hole` con el límite de `norm`; la medida la hace el DRC |
| Alivio térmico en planos (9.1.3) | N | |
| Rutas a 45°, sin ángulos agudos, longitud mínima (10.1.3) | R | métricas y `layout.py simplify`; sin límite que bloquee |
| Alimentación y tierra anchas, retorno, borde único (6.1.2) | R | `rules/engineering.md` |
| Desacople junto al pin (6.1.2, 6.4.6) | R | idem |
| Partición analógico/digital por zonas (3.6.1, 6.1.3) | R | idem |
| Impedancia controlada y apilado (6.4) | R | exige apilado; no calcula impedancia |
| Apilado simétrico, balance de cobre, alabeo (5.2.4) | R | se registra el apilado |
| Espesor de cobre y tolerancia (Tablas 4-5, 10-1, 10-2) | R | `net-requirements.json` |
| Acabado y material, Tg (4.3, 4.4) | R | `supplier.json` |
| Máscara: aperturas, puentes, vías tapadas (4.5.1) | R | |
| Serigrafía: tamaño mínimo, sobre pads (4.6) | V | reglas de texto y de separación serigrafía-cobre en KiCad; `norm` carga 1,5 mm y 0,3 mm |
| Pieza y cobre respecto del borde (8.1.2, 3.5.4.1) | R | el cobre al borde ya lo impone `min_copper_edge_clearance`; la pieza al borde sólo se comprueba al girar |
| Tamaño estándar, panel, rieles (5.2.2, 5.5) | R | campos de `supplier.json` |
| Fiduciales, agujeros de herramienta, datums (5.4.3) | R | |
| Paquete de documentación, notas, lista de partes (11, 3.4) | R | |

## Ensamble

| Requisito | Estado | Cómo |
| --- | --- | --- |
| Orientación paralela o perpendicular y consistente, polaridad (8.1.3, 3.5.3.5) | V | `layout.py orient` (eje común por tipo, 180° libre) |
| Sin solape de patios, accesibilidad (8.1.4) | V | DRC de KiCad y patios en `layout.py` |
| Huellas y land patterns (10.2.2, 8.4) | R | |
| Soldadura por onda o reflujo, sombra (8.1.2, 8.2.4) | R | |
| Pasta, BOM y posiciones para colocación (11.1) | R | se generan; rotaciones y lados se revisan a mano |
| Disipación y separación de fuentes de calor (7) | R | |
| Conectores hacia afuera, enclavamiento (8.2.5, 3.5.5) | R | |
| Altura y envolvente (8.1.5) | R | revisión 3D |
| Rejilla de colocación (8.1.2) | N | |
| Soporte de piezas pesadas, alivio de tensión, montaje THT (5.3.2, 8.1.9, 8.1.11, 8.3) | N | |

## Prueba

| Requisito | Estado | Cómo |
| --- | --- | --- |
| Punto de prueba por nodo, 0,9 mm, rejilla 2,5 mm, un lado (3.5.4.1, 3.5.6.5) | V | `check`: `testAccess` (all, strategic o none con motivo) en `net-requirements.json`; mide cobertura de redes y tamaño del punto; la rejilla y el lado no |
| Datos de prueba de placa desnuda IPC-D-356 (3.5.6.1) | R | |
| Plan de pruebas y puesta en marcha | R | prueba de banco en `engineering.md` |
| Lista de testabilidad del Apéndice A | N | |

## Cómo seguir subiendo

`ipc.py check` ya exige, además de pista, separación, agujero y anillo, las reglas de KiCad de borde de cobre,
separación entre agujeros, diámetro de vía, texto y serigrafía, y mide la relación espesor/agujero. Cada una necesita
un límite con origen y fuente; `norm` carga el de la norma cuando existe (texto y separación entre agujeros) y el
resto sale de las capacidades del fabricante. Lo que queda: pieza al borde, alivio térmico, rejilla, máscara,
rejilla y lado de los testpoints, soporte de piezas pesadas y los R que dependen de huellas (la placa de Mi-Producto-PCB aún no las tiene).

## Fuentes y límites

- Recibidas: IPC-2221 (1998), borrador de IPC-2221B (junio de 2007) e IPC-2221A. La 2221A llegó truncada
  (sólo hasta 1.6.2), así que no se cargó ninguna de sus tablas.
- Las dos revisiones cargadas **difieren**: p. ej. la separación B2 de 0–50 V es 0,1–0,6 mm en 1998 y 0,64 mm en el
  borrador, que además marca esa tabla como «a revisar». Por eso `ipc.py norm` exige `--revision` y la elige la
  persona según el contrato; el borrador se señala como borrador.
- Los PDF no se copian al repositorio (licencia); quedan fuera de Git en `docs/sources/licensed/`.
- Un porcentaje de DFM no es una certificación: el fabricante manda con su propia tabla de capacidades.
