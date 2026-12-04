# Instalación desde ZIP de prueba — 2026-10-24

Se copió el árbol de trabajo del kit a `.kit-cache/zip-install-probe-20261024/source/Kit-IA-PCB`, se ejecutó `export_kit.py` **en esa copia** y se extrajo el ZIP
en un producto nuevo bajo `.kit-cache/zip-install-probe-20261024/product`.
El artefacto usa el nombre 1.4.0 porque `kit.json` aún no se cambió; es un
**paquete de prueba no publicado**, no una entrega de esa versión.

El ZIP pasó `testzip`, todas sus entradas quedaron bajo `Kit-IA-PCB/`, no
incluyó cachés ni `.pcb-local`, y el SHA-256 coincidió con el manifiesto de
**102 archivos**. `install.py check` y `plan` se ejecutaron sobre el producto
extraído antes de escribir. El primer `apply` se detuvo al no poder ejecutar
el enlace WinGet de `uv` desde el sandbox de la prueba; no hubo instalación
parcial en ese intento. Se reanudó con el `uv` ya instalado, con caché y Python
de prueba dentro de `.kit-cache/zip-install-probe-20261024`, sin cambiar la
instalación global.

La reanudación terminó `apply=0`, `verify=0`, smoke de los tres MCP en `OK`.
La segunda aplicación terminó `0` y el plan posterior mostró `fileChanges=[]`.
No se creó `.git` en el producto. Los stdout/stderr de cada etapa se guardaron
en la misma carpeta de prueba. `mcpConnection=NOT_APPLICABLE` continúa
correctamente: instalar y descubrir servidores con un cliente MCP aislado no
demuestra que Codex los haya conectado en una sesión confiada.

La prueba cubre Windows AMD64 con Python 3.14.3, KiCad CLI 10.0.6 y uv 0.11.23.
No cubre macOS/Linux, una cuenta de Codex autenticada, instalación del sistema
desde cero ni fabricación. No se modificó el ZIP oficial en `dist/`, no se
creó commit ni se entregó una versión.
