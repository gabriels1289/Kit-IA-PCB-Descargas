# Calidad de layout: ruteo, orientación y legibilidad

Origen: tres problemas recurrentes del kit: pistas con desvíos innecesarios, resistencias forzadas
a una orientación uniforme aunque girarlas acorte el ruteo, y referencias/valores que se pisan en
el esquemático. Una captura de la persona usuaria mostró el caso típico: las resistencias serie de
22 Ω (R3/R4) de D+/D− entre el ESP32 y el USBLC6, cuyas pistas mejoran al girarlas 180°.

## Causas encontradas (auditoría)

- **El kit no tenía código de placement, ruteo ni posicionamiento de textos.** El ruteo es
  Freerouting mediante `autoroute_pcb` del MCP comunitario más trazos que coloca el LLM; los campos
  del esquemático quedan donde los deja `add_symbol`. La validación terminaba en ERC/DRC.
- **Orientación:** la causa del problema 2 era una regla absoluta en texto (`rules/stages.md`,
  `engineering.md`: «los componentes comparten orientación»), introducida en el lote anterior desde
  el pedido de un profesor. En la corrida de punta a punta el agente reorientó R3/R4 para obedecerla.
- **Ruteo:** el MCP lanza Freerouting con `-mp` y `-mt` solamente. Se midió si la causa eran sus
  opciones (ver «Hallazgo negativo»). No lo eran en esta placa.
- **Esquemático:** sin ninguna comprobación de legibilidad.

## Qué se implementó

| Módulo | Función |
| --- | --- |
| `scripts/sexp.py` | Lector de S-expressions con posiciones; las ediciones son empalmes de texto, no reescrituras |
| `scripts/layout_pcb.py` | Modelo de placa, métricas, simplificador de pistas, evaluación de orientaciones, conectividad por red |
| `scripts/layout_sch.py` | Cajas de texto, colisiones y colocación determinista de campos |
| `scripts/layout_pcbnew.py` | Giro de huellas con el Python de KiCad (pcbnew gira pads y textos juntos) |
| `scripts/layout.py` | CLI: `metrics`, `simplify`, `orient`, `fields`, `compare`, `rank`; trabaja sobre candidatos de `pcb_edit.py stage` |
| `docs/design/layout-profile.json` | Pesos y listas de protección por producto (plantilla) |

Decisiones de diseño:

- **Lector propio de S-expressions y `kicad-cli` como oráculo**, no la API IPC ni SWIG: la IPC de
  KiCad necesita una instancia abierta de la interfaz gráfica, inviable para agentes sin pantalla,
  y SWIG está en camino de retirarse. Sólo el giro de huellas usa pcbnew, porque girar pads y textos
  a mano es la fuente clásica de errores. La transformación de pads se validó contra las posiciones
  que informa KiCad en `unconnected_items`: 151 de 151 pads comparables coinciden (a 0° y 90°); el
  único desvío es SW1, que repite números de pad por diseño.
- **Aceptación:** todo candidato pasa por DRC con zonas rellenadas y se compara conjunto contra
  conjunto; además se exige conectividad por red idéntica. Si empeora algo, no se escribe. Luego
  entra por `pcb_edit.py plan/apply`.
- **Rotación (cualquier componente):** se evalúa toda pieza de dos o más pads, sea R, C, LED, diodo,
  transistor o circuito integrado: una rotación rígida conserva el número de pad y la red de cada pin
  (el cátodo sigue siendo el cátodo). Lo que impide girar es mecánico o funcional y está en
  `fixedPatterns`/`fixedRefs`/bloqueo: conectores y receptáculos USB, módulos con antena, interruptores,
  agujeros de montaje, fiduciales, etc. Esas piezas aparecen en el plan con su razón (`excluded`).
  0° y 180° siempre; 90° y 270° también; cada giro candidato debe caber (patio de la huella, contorno,
  patios vecinos que no se tocaban antes y keepouts de huellas). Puntaje = longitud de las conexiones
  aéreas reales + cruces + penalización de uniformidad por tipo de huella (preferencia con peso).
  Cambia sólo si la ganancia supera el umbral de su clase: pasivos 1 mm, otras de dos pads 1,5 mm,
  de más pads 4 mm; así los circuitos integrados casi nunca giran y una segunda ejecución no oscila.
  Las piezas con pistas conectadas se informan, no se giran. En la placa de prueba, además de
  C4/C6/C7/R3/R4, propone girar F1 (fusible) a 270°; todas las pads conservan número y red.
- **Simplificador:** fusiona tramos colineales, y prueba recta, L ortogonal o con diagonal de 45°
  sólo si la copia respeta separación (ancho real de pista + holgura), keepouts y contorno. Nunca
  alarga el cobre. No toca redes de plano, pares diferenciales, relojes/RF, objetos bloqueados ni
  pistas por debajo del mínimo del proyecto (se corrigen primero).
- **Textos del esquemático:** el ancho de un texto se calibró con el `textLength` que KiCad escribe
  en su propio SVG (329 textos: ~1,0 × tamaño × caracteres). Sólo se mueven campos; cables, pines y
  símbolos no cambian. La transformación de símbolos rotados/espejados se validó contra los extremos
  de cable (101 de 112 pines coinciden; el resto conecta a etiquetas).

## Resultados medidos

### Esquemático del producto de prueba (36 símbolos, 70 campos visibles)

| | Antes | Después |
| --- | --- | --- |
| Colisiones de texto detectadas | 56 | 3 |
| Netlist (112 conexiones) | — | idéntica |
| ERC | 6 | 6 |

Segunda ejecución: 0 cambios. Comparación visual del esquemático completo en
`.kit-cache/layout-work/sch/root/before.png` y `after.png`. **Límite:** la métrica no ve los textos de
pines ni todos los solapes con etiquetas; en la imagen quedan solapes cerca de R3/R4 y de Q1/R11.

### Placa: la misma colocación del agente, sin pistas, ruteada con y sin reorientar

Se giraron 180° C4, C6, C7, R3 y R4 (pads, números y redes conservados, verificado pad a pad).
Freerouting **no es determinista**: dos corridas del mismo flujo dieron resultados distintos, por lo
que los totales de una sola corrida no prueban nada. Se informan ambas.

Lo robusto (reproducible):

| Medida | Antes | Después |
| --- | --- | --- |
| Longitud de conexiones aéreas (todas las redes sin plano) | 381,2 mm | 369,9 mm (−3,0 %) |
| Cobre ESP32→R3 / ESP32→R4 (red ESP_DN / ESP_DP), corrida 1 | 4,98 / 5,06 mm | 2,71 / 3,68 mm |
| Mismas redes, corrida 2 | 5,02 / 5,06 mm | 2,71 / 3,68 mm |

Lo que depende de la corrida de Freerouting:

| | Corrida 1 antes → después | Corrida 2 antes → después |
| --- | --- | --- |
| Cobre total | 472,2 → 446,4 mm | 477,3 → 483,5 mm |
| Vías | 21 → 16 | 21 → 25 |
| Segmentos | 247 → 214 | 258 → 236 |
| Giros | 156 → 121 | 167 → 139 |
| Sin conectar (placa cruda) | 3 → 3 | 4 → 2 |

Conclusión: el giro acorta de forma consistente el tramo ESP32→resistencia (lo que mostraba la
captura de la persona usuaria: la pista sale recta del pin) y la simplificación reduce siempre
segmentos y giros, pero **el total de cobre y vías no mejora de forma fiable** porque el ruido de
Freerouting (±10 mm de cobre, ±5 vías) es mayor que el efecto medido con dos corridas. En la corrida 2
el tramo resistencia→USBLC6 de D+ quedó peor (22 mm y 2 vías) por el propio ruteador.
Antes/después de la zona USB (corrida 1): `docs/development/img/2026-10-28-layout-usb-antes-despues.png`.

Por eso se añadió `layout.py rank`: como cada corrida es un candidato distinto, se generan varias
y se elige la mejor por (conexiones sin rutear, hallazgos DRC, costo), en ese orden de prioridad.
Con tres placas de las pruebas elige la de menos sin conectar aunque tenga más cobre.

El paso de simplificación por sí solo, sobre la placa ya ruteada del producto (sin reorientar):
457,0 → 450,0 mm y 249 → 215 segmentos, con 0 hallazgos DRC antes y después. Sobre las placas
crudas de Freerouting: 0 hallazgos nuevos y conectividad idéntica en ambas corridas.

### Hallazgo negativo: el optimizador de Freerouting

Freerouting 2.5.0 detiene su optimizador cuando una pasada mejora menos del 2,5 %. Se probó
`FREEROUTING__ROUTER__OPTIMIZER__IMPROVEMENT_THRESHOLD=0.001` (las variables de entorno sí se leen):
el optimizador sigue 10 pasadas (la puntuación interna sube de 734 a 882) y tarda unas 5 veces más,
**pero el `.ses` guardado es idéntico** al de la corrida por defecto salvo el nombre. No se añadió al
kit. La causa de los desvíos no es ese umbral; sí lo es la colocación, y las pistas finas que
Freerouting deja junto a pads de paso fino (0,15 mm) siguen requiriendo corrección.

## Pruebas

`tests/test_layout.py` (21 pruebas, sin KiCad): A recta libre → un segmento sin vías; B rotación 180°
y preferencia con peso; C obstáculo; D simplificación sin tocar otras redes; E congestión (atajo
rechazado); F red protegida y pares; G/H campos con símbolos rotados y espejados; I segunda ejecución
sin cambios; transformación de pads; conectores, módulos y piezas bloqueadas nunca giran; LED y piezas de varios pads sí pueden, con umbral mayor.
Caso J: `tests/evaluation/layout_real.py` sobre una copia de la placa real. Suite completa: 116 OK.

## No resuelto / límites

- **Optimización global (caso E avanzado):** sólo hay evaluación local por cadena y rechazo del atajo
  que cruza otra red. No hay congestión ponderada ni reordenamiento de redes; queda para una segunda
  etapa. No se implementaron A*/Theta* ni un router propio: Freerouting sigue siendo el router.
- **Alta velocidad (caso F):** se protegen por nombre (pares, reloj, RF) o por lista; no hay
  ajuste de longitud ni impedancia. El perfil por tipo de red está limitado a pesos globales y listas.
- **Orientación con pistas ya hechas:** se informa; reorientar exige rutear de nuevo (flujo: orientar
  antes de rutear).
- La placa cruda de Freerouting trae 71 hallazgos (anchos de 0,15 mm, 3 sin conectar); el kit no los
  limpia solo. La simplificación no empeora ninguno.
- Un DRC en cero no prueba buen trazado; un ERC en cero no prueba legibilidad: ahora se miden por
  separado, pero la revisión visual humana sigue siendo necesaria.
- Los pesos por defecto (`length 1, via 5, bend 0,3, segment 0,1`) son puntos de partida, no calibrados
  con varias placas.
