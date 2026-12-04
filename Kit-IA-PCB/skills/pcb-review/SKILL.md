---
name: pcb-review
description: Revisa esquemáticos, PCB, evidencia ERC/DRC y requisitos IPC aplicables, o resuelve hallazgos de un diseño existente.
---

Lee {{KIT}}/rules/entry.md, engineering.md y standards.md sólo para el alcance revisado.
Comprueba Git/fuentes e índices vigentes. Ejecuta pcb.py check cuando se haya modificado
hardware o reglas. Consulta net-graph para conectividad; corrobora fuente y datasheet.
Ejecuta `scripts/ipc.py check` y revisa sus filas: ancho de pista por corriente, límites contra las
reglas de KiCad y lo medido, clase registrada. Revisa reglas KiCad, matriz, exclusiones, peor caso, alimentación, retorno, huellas,
manufactura y mecánica según componentes presentes.
Comprueba que el diseño respete los parámetros de supplier.json y, si el diseño está terminado,
que docs/manufacturing/ALTERNATIVES.md tenga alternativas de fabricación/montaje con fuente y fecha.
Da hallazgos con gravedad, ubicación, evidencia y remedio; separa incertidumbre de defecto.
Si procede, delega revisión independiente según orchestration.md. Revalida correcciones.
Una revisión documental/automática no prueba funcionamiento ni certificación IPC.
