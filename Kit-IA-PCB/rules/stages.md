# Etapas con validación de la persona

El diseño avanza por etapas. Al terminar cada una el agente presenta el resultado en
lenguaje sencillo y espera el visto bueno de la persona antes de empezar la siguiente.
Un visto bueno vale para esa etapa y esa revisión; si luego cambia el esquema, la lista
de componentes o la placa, las etapas posteriores vuelven a validarse.

| Etapa | Entrega | La persona valida |
| --- | --- | --- |
| 1 `schematic` | Esquemático con ERC en cero, cálculos y fuentes | El circuito |
| 2 `components` | Lista de componentes con huellas, LCSC y ciclo de vida | Los materiales |
| 3 `simulation` | Resultado con modelo y condiciones, o motivo de omisión | El resultado |
| 4 `pcb` | Placa con DRC y paridad en cero, revisada visualmente | La placa |
| 5 `closeout` | Caja, archivos de fabricación, documentación y presentación HTML | El paquete candidato |

La simulación es opcional: si no hay modelo confiable o no reduce incertidumbre, se omite
con `--skip --reason` y el motivo queda registrado. No se fabrican gráficos para llenar la etapa.

## Registro

`scripts/stages.py` guarda el estado en `docs/project/requirements.json` (`stages`).
`status` muestra la etapa vigente; `approve --stage <nombre> --approved-by usuario`
registra el visto bueno y rechaza saltar etapas. El script no puede comprobar que una
persona aprobó: registrar sólo tras su confirmación explícita en la conversación, nunca
por inferencia ni por silencio. `reopen --stage <nombre>` reabre una etapa y las siguientes.

## Esquemático legible (etapa 1)

- Con muchos bloques o con detalle que lo amerite, usa hojas jerárquicas: una hoja raíz con los
  bloques y las conexiones entre ellos, y una hoja por función (alimentación, microcontrolador,
  interfaz, etc.) con pines jerárquicos. Un circuito pequeño que cabe legible en una hoja no se divide.
- Cablea las conexiones con cables siempre que se pueda seguir el trazo: es lo que una persona
  entiende más rápido. Reserva las etiquetas (locales o globales) para buses o redes con muchos
  destinos, alimentación y tierra, y para cuando el cable cruce demasiadas veces o vuelva confuso el dibujo.
  Un esquema donde todo se une sólo por etiquetas es un defecto de legibilidad, no un estilo válido.
- Con el MCP de KiCad: `add_hierarchical_sheet`, `add_sheet_pin`, `add_hierarchical_label`, `add_wires` y
  `add_junctions`. Si el esquemático ya existe en una sola hoja, un generador del proyecto (como
  `hardware/scripts/generar_esquematico.py`) puede reorganizarlo; la netlist se compara por conjuntos de
  `referencia.pin`, no por nombre, porque las redes locales pasan a llevar el prefijo de su hoja.
- Mide con `layout.py metrics --file <hoja>`: informa cables, etiquetas locales, globales y jerárquicas, y
  hojas hijas (`connections`). Deja el ERC en cero tras reorganizar; la netlist no debe cambiar.
  Una etiqueta por red con nombre es aceptable (nombra la red); una etiqueta en cada pin, no.

## Lista de componentes (etapa 2)

Usar docs/design/COMPONENTS.md. Por cada pieza: referencia, MPN y fabricante exactos,
huella, número LCSC si existe, estado de ciclo de vida, reemplazo sugerido, fuente y fecha.
Estados: `activo`, `nrnd` (no recomendado para diseños nuevos), `eol-anunciado` (con fecha
de fin si la publica), `obsoleto` y `no-verificado`. Si el fabricante anuncia que saldrá de
producción y ya existe un reemplazo, proponerlo; si no se puede verificar, indicarlo como
`no-verificado` en lugar de suponerlo vigente. Registrar también stock del distribuidor con
fecha: es un dato que caduca. Un reemplazo es una propuesta que la persona acepta o rechaza.

Código de parte: el MPN (número de pieza del fabricante) identifica la pieza con independencia del vendedor; los
códigos de Digi-Key (DKPN), Mouser o LCSC son del vendedor y dependen del encapsulado y del embalaje. Se registra el
MPN y, si se verificó en la página del distribuidor, también el código del vendedor con fecha. Nunca se inventa un MPN:
si no se pudo verificar, queda vacío o `no-verificado`. Un MPN de pasivo se elige con la huella ya decidida, porque el
paso entre patas y el tamaño del cuerpo cambian de una serie a otra.

Piezas y módulos sin datos (huella, pines, medidas): preguntar a la persona si los aporta ella (plano, hoja de datos,
medida con calibre) o si se buscan en internet. Si se buscan, usar primero la fuente del fabricante (archivos de placa,
planos mecánicos, hoja de datos) y citarla en el generador o en la huella. Los datos que sólo salen de un supuesto (paso
estándar, contorno aproximado) se marcan como tales. En ambos casos la persona los valida antes de usarlos, y no se da
por buena una geometría sin esa validación.

## Disposición de la placa (etapa 4)

- Bornes y conectores de cable, hacia afuera sobre el borde de la placa.
- Buen arte: los componentes de un mismo tipo (misma huella) se mantienen en la misma disposición,
  todos verticales o todos horizontales. Girar 180° se permite siempre que simplifique el camino
  (no cambia el eje). Salir del eje común es la excepción, sólo si mantenerlo complica demasiado la
  placa: se mide con un peso (`uniformPenaltyMm`) y nunca es una restricción. Polaridad marcada y visible.
- Textos y referencias legibles de izquierda a derecha y de arriba hacia abajo, sin quedar
  bajo componentes, vías ni pads, ni cortados por el borde.
- Ante la duda, consultar la norma aplicable (rules/standards.md) y registrar cuál se usó.
- Antes de pedir el visto bueno de la placa: `ipc.py check --write` y resolver cada fila pendiente
  (corregir el diseño, registrar el límite con su fuente, o proponer una excepción que la persona acepte).
  `stages.py approve pcb` lo exige.

## Trabajo con planes de suscripción

La mayoría de las personas usa un plan de suscripción de su aplicación de IA (con cupo de
uso y límite de contexto), no una API. Una sesión puede cortarse en cualquier momento, por
lo que cada etapa se trabaja en tramos cortos: al terminar cada tramo (por ejemplo, placas
colocadas, ruteo aplicado, DRC corregido) registra el estado en el diario de sesión
(`journal.py`) con el siguiente paso, de modo que la sesión siguiente retome sin repetir
trabajo. Prefiere una herramienta o script del kit a una secuencia larga de llamadas
sueltas, resuelve sin consultar los detalles técnicos que el kit ya decide, y consulta a la
persona sólo lo que sea suyo (aprobar una etapa, costos, riesgos).

## Restricciones y preferencias de layout

Obligatorias (no se rompen para mejorar un resultado): conectividad, correspondencia pad-pin-red,
polaridad y orientación funcional, contorno y dimensiones, keepouts, separaciones eléctricas,
reglas térmicas y de fabricación, objetos bloqueados y restricciones propias de cada componente.
Optimizables (pesos configurables en `docs/design/layout-profile.json`): eje común por tipo de componente,
alineación, simetría, agrupación y cercanía a la posición inicial.

El agente propone y el motor del kit calcula y compara; el resultado se acepta sólo si ERC/DRC y la
conectividad no empeoran (`scripts/layout.py`, ver rules/engineering.md). Un DRC en cero no prueba
que la placa esté bien trazada, ni un ERC en cero que el esquemático se lea: se miden por separado.
