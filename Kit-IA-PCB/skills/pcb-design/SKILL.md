---
name: pcb-design
description: Diseña o modifica esquemáticos y placas KiCad desde requisitos definidos, incluyendo componentes, cálculos, placement y ruteo.
---

Lee {{KIT}}/rules/entry.md y {{KIT}}/rules/engineering.md.
Avanza por etapas según {{KIT}}/rules/stages.md: presenta cada etapa y espera el visto bueno
de la persona; regístralo con scripts/stages.py approve sólo tras su confirmación explícita.
Si faltan decisiones del producto, aplica pcb-intake primero. Consulta standards.md sólo
para criterios que se activen y manufacturing.md cuando condicionen las reglas.
Antes de fijar tamaño de placa, capas, reglas o encapsulados lee docs/manufacturing/supplier.json:
sus parámetros verificados son límites de lo realizable, no dimensiones óptimas. Si aún no hay
fabricante confirmado, usa reglas conservadoras y regístralo como supuesto del agente.
Trabaja con MPN/datasheets exactos, bibliotecas portables y evidencia por decisión.
Comprueba las herramientas descubiertas: no inventes nombres/parámetros de MCP.
El MCP es comunitario; inspecciona y guarda cambios, reabre KiCad cuando haga falta y
evita editar el mismo archivo desde la GUI y el agente simultáneamente.
Antes de un lote de escrituras, enumera archivos y cambios previstos, registra hashes
de las fuentes y conserva una copia local con `pcb.py backup` (guarda `hardware/` bajo
`.pcb-local/backups` con sus hashes; no uses mkdir/cp sueltos). Si algún archivo
cambia desde ese registro, detén el lote y vuelve a inspeccionar. Tras escribir,
relee las fuentes y comprueba qué archivos cambiaron realmente; no deduzcas éxito
de la respuesta del MCP. Para reemplazos de archivos KiCad preparados fuera de
`hardware/`, usa `scripts/pcb_edit.py stage/plan/apply` (`stage` crea la carpeta candidata): el plan compara hashes, muestra
un diff acotado y `apply` guarda copias, ejecuta `pcb.py check` y revierte cuando
puede comprobar que nadie cambió las fuentes después. Consulta
`docs/pcb-edit.md` antes de usarlo. Las escrituras directas del MCP no pasan por
este control; no las presentes como transacciones del kit.
Esquemático legible (rules/stages.md): hojas jerárquicas cuando el circuito crece y cables antes que etiquetas.
Calidad de layout (rules/engineering.md, «Flujo de calidad»): sobre candidatos de `pcb_edit.py stage`, usa
`scripts/layout.py fields` (textos del esquemático), `orient` (orientación de cualquier pieza de 2 o más pads antes de
rutear; los componentes de un mismo tipo van en el mismo eje y salir de él es una excepción con peso;
girar 180° es libre), `simplify` (tras rutear) y `compare` (métricas antes/después). El
motor calcula y descarta lo que empeora; tú decides la estrategia y no calculas geometría a mano.
Normas IPC (rules/standards.md): registra la clase con `ipc.py set-class`, declara corriente y fuente por red en
docs/design/net-requirements.json, los límites con fuente en docs/compliance/limits.json, y calcula anchos con
`ipc.py width`; antes de pedir el visto bueno de la placa ejecuta `ipc.py check --write`.
En la etapa de placa, rutea con `autoroute_pcb` (ya instalado, consentido; ver engineering.md) y revisa
el resultado; no consultes a la persona por Java ni por el método de ruteo.
Tras cambios relevantes ejecuta pcb.py check y revisa visualmente. Si falta una capacidad,
usa KiCad CLI/API documentada o registra el bloqueo sin simular una operación exitosa.
Al terminar el diseño completa docs/manufacturing/ALTERNATIVES.md según manufacturing.md
(quién más podría fabricar y/o montar); la consulta pública puede delegarse a pcb-investigacion.
Cierra sesión con el estado real de diseño y pruebas.
