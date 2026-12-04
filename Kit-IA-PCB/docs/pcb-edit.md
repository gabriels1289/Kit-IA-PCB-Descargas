# Edición preparada de fuentes KiCad

Este flujo aplica reemplazos de archivos de `hardware/` y también crea archivos nuevos del mismo tipo
(por ejemplo las hojas hijas de un esquemático jerárquico: `beforeSha256` queda en `null` y restaurar
el plan los elimina). No sirve
para comandos MCP que escriban directamente ni controla la GUI de KiCad. Cierra
la GUI antes de aplicar y mantén un solo escritor. El resultado de ERC/DRC es
una comprobación automática; el diseño sigue requiriendo inspección visual.

1. Crea la carpeta privada `.pcb-local/edit-candidates/<caso>/` con
   `python Kit-IA-PCB/scripts/pcb_edit.py stage --root . --case <caso>`: copia allí
   los archivos KiCad de `hardware/`, conservando subcarpetas, hojas hijas, tablas
   y bibliotecas locales. Usa un nombre nuevo: rechaza candidatos existentes y
   enlaces. Omite carpetas ocultas, `*-backups`, `production` y `legado`; recursos
   externos a `hardware/` necesitan resolución aparte. Prepara en ella las
   versiones candidatas. No trabajes sobre el archivo original en `hardware/`.
2. Escribe un manifiesto JSON en esa carpeta, por ejemplo:

   ```json
   {"changes": [
     {"source": ".pcb-local/edit-candidates/caso/placa.kicad_pcb",
      "target": "hardware/placa.kicad_pcb"}
   ]}
   ```

3. Desde la raíz del producto, ejecuta:

   ```text
   python Kit-IA-PCB/scripts/pcb_edit.py plan --root . --manifest .pcb-local/edit-candidates/caso/edit.json --schematic hardware/placa.kicad_sch --board hardware/placa.kicad_pcb
   python Kit-IA-PCB/scripts/pcb_edit.py apply --root . --plan .pcb-local/edit-plans/<id>.json
   ```

   Revisa `changes`, hashes y `diffPreview` del plan antes de aplicar. `apply`
   exige que todo `hardware/` conserve el snapshot inicial y que el candidato
   tenga el mismo hash. Admite `.kicad_sch`, `.kicad_pcb`, `.kicad_pro` y
   `.kicad_dru`, con un máximo de 64 MiB por candidato. Guarda copias bajo
   `.pcb-local/edit-backups/<id>/`, reemplaza archivos y ejecuta `pcb.py check`
   antes y después con el esquemático y la placa indicados. Si hay hallazgos
   iniciales, repite la referencia y exige que sea reproducible. Compara cada
   hallazgo ERC/DRC por contenido exacto, además de la versión y las opciones;
   una violación nueva detiene la edición aunque el recuento total no aumente.
   Si KiCad no genera informes completos o algo cambia, restaura sólo cuando
   los hashes demuestran que no sobrescribe trabajo ajeno.
   Un estado `needs-manual-review` exige comparar fuentes y copias a mano.
   `backup-failed` indica que el respaldo quedó incompleto y no se aplicó nada.
   `baseline-unstable` consume el plan antes de escribir y conserva las rutas
   de los dos informes iniciales que no coincidieron.

4. Si la edición aplicada debe deshacerse y nadie modificó después `hardware/`:

   ```text
   python Kit-IA-PCB/scripts/pcb_edit.py restore --root . --plan .pcb-local/edit-plans/<id>.json
   ```

   Antes de escribir se verifican todos los respaldos; al terminar, el snapshot
   debe coincidir con las fuentes originales para anunciar `restored`.

Un plan se consume una vez. Ante un cambio concurrente, genera otro plan desde
fuentes actuales. El lock `.pcb-local/hardware-edit.lock` sólo coordina este
script; no bloquea aplicaciones externas. Si queda tras una caída, verifica
procesos y archivos antes de retirarlo manualmente. Diseños con hallazgos
previos pueden pasar si la referencia es estable y no aparecen hallazgos nuevos.
En una demo grande, KiCad 10.0.6 produjo diferencias DRC aun sin modificar las
fuentes: el flujo la rechaza antes de escribir; no reduce la comparación a un
recuento porque eso podría ocultar una violación nueva.
