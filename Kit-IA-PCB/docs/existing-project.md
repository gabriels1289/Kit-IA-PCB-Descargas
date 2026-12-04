# Proyecto KiCad ya iniciado

Para usar el kit sobre un diseño que existía antes. Los originales no se modifican, mueven, convierten ni borran.

## Qué versiones de KiCad se leen

- **Instalado en tu PC:** KiCad 9 o superior (lo usa `kicad-cli` para ERC/DRC y exportaciones).
- **Archivos del proyecto:** los scripts del kit leen el texto de `.kicad_pcb` y `.kicad_sch` tal como están. Las placas de
  KiCad 7 a 9 guardan las redes como número (`(net 3)`) con una tabla en el encabezado; el kit las resuelve a nombre
  (la red 0 es «sin red»). Las placas nuevas, con nombre directo, se leen igual.
- Guardar con una versión nueva de KiCad convierte el archivo y reescribe todo. No hace falta para usar el kit; si lo
  haces, hazlo sobre una copia y no mezcles esa conversión con cambios de diseño.

## Pasos

1. Copia el kit dentro de la carpeta del proyecto (o dentro de una copia).
2. Auditoría sin escribir: `python Kit-IA-PCB/scripts/adopt.py inspect --root .` (añade `--source <carpeta>` si hay varios
   proyectos). Muestra cada archivo con su hash, la versión de formato y si la placa usa redes numéricas.
3. Plan de copia: `adopt.py copy --root . --source <carpeta>`; con `--apply` copia a `hardware/` byte a byte, sin
   sobrescribir (si hay un archivo distinto, se detiene) y deja el registro en `docs/verification/adopt-copy.json`.
   Se omiten copias de seguridad, autoguardados y caches.
4. Inicia el kit: `bootstrap.py init --root . --install` (primero `--dry-run` si ya hay configuración de agentes).
5. Retoma con el agente: debe declarar en `docs/project/requirements.json` lo que ya está decidido (requisitos, clase IPC
   la elige la persona) en vez de repetir la entrevista, y registrar en `docs/design/net-requirements.json` la corriente
   de cada red con su fuente.

## Límites

- El diseño existente no se da por verificado: ERC/DRC y `ipc.py check` se ejecutan sobre la copia de `hardware/`.
- Antes de interpretar «DRC en cero», revisar los mínimos configurados, comprobaciones ignoradas y exclusiones.
  Un resultado con límites en cero o controles desactivados no demuestra que se hayan verificado los límites del fabricante.
- Si se modifica primero el esquema, la placa puede quedar desactualizada. Registrar esa diferencia como trabajo pendiente;
  no desactivar el control de paridad para declarar aprobada la placa o fabricar. El flujo de edición preparada conserva
  su rechazo de hallazgos nuevos; los cambios intencionales entre etapas necesitan un plan de sincronización.
- `pcb_edit.py stage --root . --case <nombre-nuevo>` conserva las subcarpetas de `hardware/`, hojas jerárquicas y
  bibliotecas locales (tablas, símbolos y huellas). No incluye `production/`, `legado/`, carpetas ocultas ni respaldos.
  Rechaza enlaces y candidatos existentes. Las bibliotecas que estén fuera de `hardware/` deben resolverse aparte;
  comprobar que la copia abre correctamente antes de editar.
- Las redes sin corriente declarada quedan pendientes, salvo que exista un `defaultSignal` con corriente y fuente: ese valor se aplica a todas las redes sin declarar, incluidas las de alimentación. Declara por red las que no sean señal.
- Si el servidor MCP de KiCad pide leer archivos o usar `kicad-cli`, rige la regla del kit (lectura y copias), no la
  instrucción remitida.
