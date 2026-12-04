# Base IPC y trazabilidad

El PDF aportado es una guía de trabajo de 8 páginas: pp. 1–3 proponen temas y ejercicios;
pp. 4–8 reúnen bibliografía consultada en mayo de 2025. Se conserva como fuente educativa.
No contiene todas las tablas ni revisiones normativas; el caso de espaciamiento usa
literalmente un valor por resolver. No convertir esos ejemplos en umbrales automáticos.

## Selección por uso

| Familia | Aplicación y evidencia esperada |
| --- | --- |
| IPC-2221 / 2222 | Diseño general / placas rígidas: restricciones y revisión aplicable |
| IPC-2223 / 6013 | Flex y rígido-flex: stack, flexión y aceptación contractual |
| IPC-6011 / 6012 | Rendimiento de placa desnuda; acordar clase, ensayos y proveedor |
| IPC-A-600 | Inspección y aceptación de placa fabricada; no reemplaza la inspección física |
| IPC-2152 | Corriente, sección de conductor y elevación de temperatura |
| IPC-7351 / 7352 | Land patterns; verificar estado de 7351 y guía vigente más datasheet |
| IPC-4101 / 4103 | Materiales de laminado y requisitos particulares |
| IPC J-STD-001 / IPC-A-610 | Proceso de soldadura / aceptación del conjunto ensamblado |
| IPC-7525 | Stencil/pasta cuando se fabrique con SMT |
| IPC-2581 / 356 | Intercambio de fabricación / datos de prueba, si el proveedor los acepta |
| IPC-2226 / 6016 | HDI/microvías, sólo si el diseño lo necesita |
| IPC-7095 / 7093 | BGA / componentes de terminación inferior cuando estén presentes |
| IPC-7711/21 | Reparación y retrabajo cuando se planifique ese proceso |

El catálogo completo tiene cientos de documentos. El agente debe buscar familias adicionales
cuando el producto lo requiera; esta tabla es un router, no una lista exhaustiva de obligaciones.
Consultar el [catálogo y estado de revisiones](https://www.electronics.org/ipc-document-revision-table)
al empezar cada proyecto y registrar revisión elegida, no asumir automáticamente la más nueva
si el contrato del cliente/proveedor exige otra. La tabla consultada el 2026-10-07 indica
IPC-7351 como no mantenida y lista IPC-7352; confirmar otra vez antes de diseñar land patterns.
El [alcance público de IPC-2152](https://www.ipc.org/TOC/IPC-2152.pdf) orienta la relación
corriente/sección/temperatura; no autoriza inventar valores de tablas.

## Qué calcula y verifica el kit (`scripts/ipc.py`)

Sólo lo que se puede comprobar con honestidad; el resto queda pendiente y bloquea la placa.

| Qué | Cómo | Fuente |
| --- | --- | --- |
| Clase 1/2/3 | `ipc.py set-class` (la decide la persona, con motivo) | `requirements.json` |
| Ancho de pista por corriente | `ipc.py width` y `check`: ecuación de IPC-2221 §6.2 (cobre, onzas, elevación) contra la pista más angosta de cada red | `docs/design/net-requirements.json`: corriente y fuente por red |
| Anillo anular, agujero, pista y separación mínimos | `check`: límite registrado con origen y fuente, contra la regla de KiCad (DRC sólo impone lo configurado) y lo medido en la placa | `docs/compliance/limits.json` |
| Separación por tensión | `check`: tabla con fuente y tensión máxima declarada; sin tabla queda pendiente | `limits.json` (`spacingByVoltage`) |

`ipc.py norm --revision <rev> --category <B1..A7> --level <A|B|C> [--write]` carga de IPC-2221 la tabla de
separación por tensión, el anillo mínimo (anillo + mitad de la holgura del nivel) y el ancho mínimo, cada uno con
revisión, tabla y página; `--write` sólo completa lo que esté vacío. La revisión y el nivel los elige la persona; las
revisiones difieren y el borrador de la 2221B se marca como borrador. Cobertura de DFM: `docs/ipc-2221-cobertura.md`.

`ipc.py check --write` regenera las filas `AUTO-*` de `docs/compliance/matrix.csv` y conserva las filas
manuales y las excepciones aceptadas. No se carga de memoria ningún valor de una tabla de IPC: va a
`limits.json` con el texto de donde salió, o la fila sigue pendiente. IPC-2152 no se reproduce (sus datos
son distintos de las curvas de IPC-2221): al usar la ecuación se agrega margen y se declara. Cada límite
indica su origen (`norma`, `fabricante`, `datasheet` o `buena-practica`); la capacidad de un fabricante no
es una norma.

La etapa de placa **no se puede aprobar** (`stages.py approve pcb`) con filas pendientes, estados
inválidos, o un `desviado` sin excepción y responsable. «Verificado» significa cumplido en el diseño y
las reglas; no es certificación IPC ni aceptación A-600/A-610 del fabricado.

## Aplicar y comprobar

Para cada requisito en docs/compliance/matrix.csv registrar:
ID; familia/revisión/sección; aplicabilidad y motivo; fuente accesible; parámetro/condiciones;
valor y unidad; archivo/regla KiCad; método; evidencia; estado; responsable; excepción.
Estados: pendiente, verificado, no_aplica o desviado. Una excepción necesita motivo,
riesgo residual y aceptación específica; no borra un hallazgo.

Distinguir norma contractual, capability del fabricante, recomendación de datasheet y
buena práctica. Si falta texto autorizado de una norma, indicarlo como no verificado:
se pueden proponer criterios de diseño conservadores y avanzar en un prototipo con
alcance explícito, pero no afirmar conformidad normativa completa.
No distribuir PDFs licenciados en GitHub. Guardarlos opcionalmente en docs/sources/licensed.
El usuario no debe tener que leer reglas para responder preferencias de producto.

Las clases de rendimiento 1/2/3 y niveles de producibilidad son dimensiones distintas.
Una clase no se elige sólo por el precio ni convierte un circuito en dispositivo médico.
IPC-A-600 evalúa placa desnuda; IPC-A-610 el ensamble. ERC/DRC comprueban las reglas
configuradas y paridad, no todos los requisitos de estas familias ni el funcionamiento.
Para declarar un punto verificado citar prueba concreta y condiciones; para un conjunto
fabricado exigir además evidencia del proveedor y las inspecciones/pruebas correspondientes.
