# Disponibilidad de plataformas y clientes — 2026-10-24

La instalación completa desde ZIP y los checks KiCad se ejecutaron en Windows
AMD64. La matriz de CI del repositorio declara unit tests en `windows-latest`
y `ubuntu-latest`, pero esta sesión local no ejecutó la matriz remota.

En el equipo se detectó `wsl.exe`; consultado con acceso al servicio, sólo
enumeró `docker-desktop`, no una distribución Linux de uso general. `docker`
está instalado, pero no hay daemon accesible en el pipe local. Por ello no se
usó ese entorno interno como sustituto de una prueba Linux de producto. No hay
macOS en esta máquina.

Se detectaron las CLI de Codex y Claude Code; Cursor, Gemini y OpenCode no
aparecieron en PATH, aunque eso no descarta extensiones instaladas. Codex CLI
no tenía sesión iniciada. Una invocación de lectura de Claude en la copia
instalada no respondió antes de detenerla y no dejó preflight nuevo. Estas
observaciones no verifican ni invalidan los adaptadores de esos clientes.

Pendientes de plataforma: ejecutar instalación desde ZIP y KiCad CLI en Linux
y macOS reales, registrar versiones, hooks y MCP de un cliente en cada entorno,
y repetir `verify` tras reinicio. No anunciar soporte completo por la matriz
de unit tests o por tener un ejecutable presente.
