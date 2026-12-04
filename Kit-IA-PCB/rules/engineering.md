# Diseño y revisión de ingeniería

## Esquemático

Derivar arquitectura y presupuesto de energía desde requisitos. Usar datasheet del MPN
exacto: pinout, versión de encapsulado, ratings, curvas, tolerancias y circuito recomendado.
Separar condiciones recomendadas de máximos absolutos. Documentar márgenes, arranque,
apagado, fallos, polaridad, desacople, entradas flotantes y protecciones aplicables.
Esquemático legible: hojas jerárquicas cuando crece o el detalle lo amerita, y cables antes que etiquetas salvo buses, alimentación o cruces excesivos (stages.md, «Esquemático legible»).
Anotar componentes y redes; símbolos/huellas/pines deben coincidir. Reservar MPN,
Manufacturer, datasheet, tolerancia, potencia, tensión y DNP en campos de componentes.
Usar bibliotecas del proyecto cuando se personalicen; rutas relativas para que Git sea portable.
Reservar también el campo LCSC (número de parte del catálogo) y registrar el ciclo de vida
de cada pieza según stages.md: una pieza anunciada como obsoleta se reemplaza si hay
sucesor disponible, o se deja señalada a la persona. KiCad sigue siendo la única herramienta
CAD del kit (`cad` en .pcb-kit/project.json); el catálogo LCSC se usa desde sus campos.

Para 555: elegir bipolar/CMOS según alimentación y consumo; verificar corriente de salida
y tensión real en carga. Explicar y calcular tiempo nominal, rango por tolerancia de R/C,
fuga del capacitor, disparo bajo, reset, desacople/control y comportamiento ante botón
mantenido/rebote/re-disparo. Confirmar en datasheet si el circuito necesita conformación
del disparo. La expresión nominal t ≈ 1,1 RC no prueba precisión ni inmunidad al rebote.
Un mismo cálculo (corriente, potencia, tiempo) debe dar igual en esquema, notas, BOM y
documentos entregados; con tolerancias, indicar la cota del peor caso y no el valor típico.
Dimensionar resistencia LED desde alimentación, caída y corriente elegidas; verificar
potencia en peor caso. No usar un 555 como fuente ideal de corriente.

Simular sólo cuando reduce incertidumbre: modelo conocido, procedencia, condiciones y
limitaciones. Si no hay simulador/modelo, documentar la ausencia y hacer cálculos/revisión;
no fabricar gráficos de pruebas ni sustituir mediciones por simulaciones.
Crear prueba de banco: fuente limitada, señales esperadas, tolerancias y criterios de aprobación.

## PCB y ruteo

Elegir capas/apilado/material/cobre por corriente, térmica, señales, mecánica y proveedor.
Traducir requisitos verificados a restricciones KiCad y clases de red. Registrar por cada
límite fuente, revisión, condiciones y unidad. No aplicar mínimos del fabricante como
si fueran dimensiones óptimas de diseño ni usar un perfil de baja tensión en alta tensión.

Colocar por flujo de señal y retorno: desacople junto a pines, lazos de corriente cortos,
retorno continuo, separar señales sensibles de conmutación. Ancho/cobre/vías deben
justificarse con corriente, temperatura y fabricación; impedancias requieren apilado.
Revisar anillo anular, acabado, antipads, máscara, pasta, courtyard, serigrafía, orientación,
polaridad, testpoints, fiduciales, conectores, distancia a borde/tornillos y tolerancias.
Asignar y comprobar contorno cerrado Edge.Cuts y taladros PTH/NPTH.
Bornes y conectores de cable miran hacia afuera en el borde; los textos se leen de izquierda a
derecha y de arriba abajo, sin quedar ocultos (stages.md). Los componentes de un mismo tipo van en el mismo eje (todos verticales o todos horizontales) como buen arte; girar 180° se permite si simplifica el camino, y salir del eje común es excepción por
un peso, no una regla. Antes de rutear ejecuta `layout.py orient`: evalúa 0° y 180° (y 90°/270° si el
patio de la pieza cabe) para **cualquier** componente de dos o más pads, sea resistencia, diodo, LED, transistor
o circuito integrado, porque girar la pieza conserva siempre el número de pad y la red de cada pin. Lo que decide
si una pieza puede girar es mecánico o funcional (conector que mira hacia afuera, módulo con antena,
interruptor, bloqueada por la persona: `fixedPatterns`, `fixedRefs`), no su tipo; el patio, el contorno y
los keepouts de huellas se comprueban siempre. Aplica con `--apply` sólo lo que gane más que el umbral de su
clase (pasivos 1 mm, otras de dos pads 1,5 mm, de más pads 4 mm). Las piezas excluidas aparecen con su razón. Ante la duda, consultar la norma aplicable.

Flujo de calidad (cada paso sobre un candidato de `pcb_edit.py stage`, nunca sobre `hardware/`):
1. Esquemático: `layout.py fields` reubica referencias y valores que chocan (sólo mueve campos);
   `layout.py metrics --file <.kicad_sch>` mide colisiones. Compara la netlist antes y después.
2. Placement: `layout.py orient`, luego ruteo con `autoroute_pcb`.
3. Ruteo: `layout.py simplify` fusiona tramos, acorta con rectas o diagonales y descarta toda
   propuesta que no pase DRC con zonas rellenadas ni conserve la conectividad; no toca redes de
   plano, pares diferenciales, relojes/RF ni objetos bloqueados.
4. `layout.py rank --files A B C` elige entre varias corridas de ruteo (Freerouting no es determinista);
   `layout.py compare --before A --after B` deja las métricas antes/después. Luego
   `pcb_edit.py plan/apply`.

Ruteo manual o asistido con un escritor y puntos de restauración. Para reemplazar
fuentes KiCad desde candidatos preparados, usar el flujo de `scripts/pcb_edit.py`
descrito en `docs/pcb-edit.md`; no editar la misma fuente desde la GUI a la vez.
Las escrituras directas del MCP quedan fuera de esa puerta y requieren inspección
de hashes y lectura posterior. El autoruteo (herramienta `autoroute_pcb` con Freerouting)
forma parte de la instalación del kit: Java y el jar quedan fijados en
`.pcb-local/tools/router` y la persona ya lo consintió al instalar. No pidas permiso ni
instales Java por tu cuenta; si `autoroute_pcb` dice que falta, indica repetir la
instalación con `bootstrap.py init --install --repair`. Antes de rutear: respaldo
(`pcb.py backup`), contorno, reglas del fabricante, clases de red (alimentación más
ancha) y placement revisado. Después: rellenar zonas, DRC, paridad y revisión de cada
red de alimentación y de las críticas; el resultado del autorruteador es una propuesta
a revisar, no un diseño aprobado. Comprueba que las pistas resultantes respeten el mínimo del fabricante: en KiCad 10 los
anchos de clase de red deben estar en el formato que ese programa lee (verifícalo en el
informe DRC, no en el archivo). Completa a mano lo que quede sin rutear. No prometer
que todo circuito se puede rutear automáticamente. Un solo proyecto KiCad por producto
en `hardware/`: no crees un segundo con otro nombre ni dejes restos de intentos previos. Nunca aceptar redes sin conectar
ocultándolas mediante exclusiones. Rellenar zonas, comprobar paridad, inspeccionar 2D/3D
y ejecutar pcb.py check al cambiar fuentes o reglas.

## Riesgo activado por el producto

Red eléctrica, baterías de litio/carga, alta potencia, seguridad funcional, automoción,
dispositivos médicos o radio activan investigación especializada y revisión competente
según uso/jurisdicción. Los criterios IPC de placa no reemplazan aislamiento, EMC ni
normas de seguridad del producto. Detener la liberación de esos puntos sin evidencia.
No imponer esta ruta a un circuito sencillo de LED alimentado a baja tensión.
