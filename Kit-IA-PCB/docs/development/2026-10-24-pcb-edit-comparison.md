# Comparación ERC/DRC para ediciones preparadas — 2026-10-24

## Cambio y criterio

`pcb_edit.py` ejecuta `pcb.py check` antes y después del reemplazo. Conserva
ruta y hash de los informes, exige la misma versión/opciones de KiCad y compara
el multiconjunto exacto de violaciones ERC, DRC, elementos desconectados y
paridad de esquema. Una violación nueva se rechaza aunque desaparezca otra y
el total permanezca igual. Si ya hay hallazgos, ejecuta dos referencias antes
de escribir; si difieren, el plan no se aplica. Se vuelve a comprobar el hash
del candidato justo antes de cada escritura. `pcb.py check` devuelve la ruta
del informe en su resultado, sin depender de leer un puntero global posterior.
Un resultado `baseline-unstable` consume el plan y conserva las rutas/recuentos
de ambas referencias; no permite repetir la misma aplicación hasta que una
comparación azarosa coincida.

## Pruebas y hallazgos

- Pruebas de comparación sintética: hallazgos previos idénticos pasan; otro
  hallazgo con igual recuento falla y revierte; una referencia variable se
  rechaza antes de copiar o escribir; se leen las cuatro colecciones de
  hallazgos de informes KiCad. También se prueba el candidato modificado
  durante el check inicial.
- `python -m unittest discover -s tests -q`: 76 pruebas aprobadas tras estos
  cambios; `git diff --check` y compilación de los scripts modificados pasaron.
- KiCad 10.0.6 sobre la demo pequeña `RoyalBlue54L-NFC-Antenna`, en una copia
  bajo `.kit-cache/pcb-edit-small-20261024`: **12 hallazgos antes y 12 después**,
  mismo contenido, edición preparada aplicada y restaurada; hashes originales
  de hardware recuperados. La edición añadía sólo una línea en blanco y no
  prueba una modificación electrónica útil.
- La demo grande `RoyalBlue54L-Feather` produjo **942 y 941 hallazgos** en dos
  checks de los mismos archivos restaurados; hubo 16 entradas nuevas y 17
  ausentes al comparar reportes exactos. Por ello el flujo rechazó el plan en
  `.kit-cache/pcb-edit-baseline-20261024` sin escribir hardware. La variación
  parece ligada a DRC con zonas/trazas; su causa exacta sigue sin demostrar.
  Un simple recuento tampoco hubiera detectado sustituciones de violaciones.

## Límites y continuación

Comparar entradas completas es deliberadamente conservador: un cambio benigno
que altere la representación de una violación preexistente puede ser rechazado.
No hay prueba de que la puerta controle escrituras directas del MCP o ediciones
de la GUI. El siguiente paso es medir esas rutas y definir una integración
que impida saltarse el flujo antes de declararlo seguro para agentes.
