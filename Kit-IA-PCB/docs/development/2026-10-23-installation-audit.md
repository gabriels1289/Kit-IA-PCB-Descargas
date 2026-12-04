# Auditoría de instalación y evolución — 2026-10-23

## Arquitectura original

El kit es Python 3.11+ con scripts de biblioteca estándar. `iniciar.ps1`/`iniciar.sh`
invocan `bootstrap.py`, que crea configuración por producto, adaptadores de siete
clientes, tres entornos MCP con locks, copias y manifiesto. `context.py`, `preflight.py`,
`smoke.py` y `pcb.py` ejecutan diagnóstico, grafos y validaciones. Las fuentes de verdad
del producto viven en requisitos, decisiones y sesiones; UAMES es memoria auxiliar.
No hay framework de aplicación ni servicio central. Git estaba modificado al iniciar
esta tarea; esos cambios se conservaron sin crear commit.

## Matriz de capacidades antes de esta mejora

| Capacidad | Estado | Evidencia y brecha |
| --- | --- | --- |
| Bootstrap local y repetible | Implementada pero mejorable | `bootstrap.py` preserva archivos; sincronizaba los tres MCP aun estando listos. |
| Detección de sistema y gestores | Parcialmente implementada | Inicio Windows detecta winget; faltaba informe uniforme previo. |
| Plan sin escritura | Implementada pero mejorable | `init --dry-run` enumera archivos; no explica dependencias ni versiones. |
| Doctor y smoke | Implementada pero mejorable | Doctor exigía proyecto iniciado; smoke comprueba MCP aislados. |
| Reparación guiada | Parcialmente implementada | Repetir init repara, sin comando e informe propios. |
| Prompt único para agentes | Ausente | No había archivo compartible en la raíz. |
| Preservación de configuración y memoria | Ya implementada y funcional | Manifiesto, bloques gestionados, copias, conflictos y `.uames` privada. |
| Conexión autenticada de clientes | Incompatible o no recomendable como promesa automática | Requiere sesión y confianza en cada aplicación. |
| ERC/DRC, fabricación candidata | Ya implementada y funcional en scripts | `pcb.py` y gates; no acreditan funcionamiento físico. |
| Rollback transaccional de ediciones PCB | Ausente | Sólo restauración selectiva de configuración de instalación. |

## Decisión de instalación

`scripts/install.py` inspecciona y planifica sin escritura; `apply/repair` delegan en
`bootstrap.py` y `verify` comprueba MCP locales. Las acciones globales quedan fuera del
núcleo y necesitan autorización de la persona. El kit dentro de la raíz del producto es
obligatorio. El instalador no inicia Git. El inicio anterior sigue disponible. Los
estados son OK, WARNING, ERROR y NOT_APPLICABLE. El informe omite rutas absolutas y
secretos; los logs locales existentes siguen siendo privados.

## Referencias externas evaluadas

| Proyecto | Estado verificado e idea | Licencia y decisión |
| --- | --- | --- |
| [Copperhead](https://github.com/copperheadhq/copperhead) | CLI fase 1 temprana; [prompt de instalación](https://github.com/copperheadhq/copperhead/blob/main/agent-install-prompt.md) como entrada breve. Adaptamos el patrón, con ejecución en scripts propios. | Apache-2.0; sin dependencia ni código copiado. |
| [KiCad Agentic MCP](https://github.com/nevenfo/kicad-agentic-mcp) | v1.2.0 declara plan tipado, revisiones, rollback y evidencia KiCad; prometedor para futuros cambios de diseño. | AGPL-3.0; no integrar ni copiar sin evaluación y aprobación expresa. |
| [KiCad MCP Pro](https://github.com/oaslananka/kicad-mcp-pro) | Herramientas MCP, ERC/DRC y control de edición documentados; madurez de cada flujo requiere prueba propia. | MIT; evaluar sólo si supera al MCP actual. |
| [CopperMCP](https://github.com/seunghyukchoe/copper-mcp) | Candidatos inmutables y aplicación explícita implementados para subconjuntos de geometría; autor reconoce límites de conversión y editor en vivo. | Apache-2.0 con excepciones por directorio; adaptar concepto, no integrar en instalación. |
| [Seeed Studio KiCad MCP](https://github.com/Seeed-Studio/kicad-mcp-server) | Análisis, ERC/DRC y edición; la edición esquemática se declara experimental y advierte conexiones imperfectas. | MIT; comparar herramientas en prueba aislada antes de reemplazar MCP. |
| [atopile](https://github.com/atopile/atopile) | Lenguaje declarativo y toolchain de reutilización de circuitos; introducirlo cambiaría el flujo de diseño. | MIT; estudiar módulos parametrizados como fase independiente. |

No se instalaron los proyectos externos. Las afirmaciones de estado proceden de sus
README actuales; no equivalen a una auditoría de código ni una prueba local.

## Roadmap priorizado

1. **P1, beneficio alto, coste medio:** probar `install.py` en Windows real con uv y en
   CI Linux; pulir recuperación de fallos de red y permisos. Dependencia: fixtures de
   entornos completos sin descargas repetidas.
2. **P2, beneficio alto, coste medio:** plan de edición PCB con revisiones, snapshot y
   evidencia KiCad, separado del instalador. Riesgo: corrupción del diseño; requiere
   pruebas de archivos abiertos y cambios concurrentes.
3. **P3, beneficio medio, coste medio:** evaluar MCP actuales frente a Pro/Seeed con
   corpus KiCad y permisos de edición; no sustituir por lista de funciones.
4. **P4, beneficio medio, coste alto:** biblioteca declarativa de módulos, BOM/DFM y
   trazabilidad de correcciones validadas; decidir luego de casos de uso medidos.

## Verificación y cierre

- `python -m unittest discover -s tests -q`: 58 pruebas aprobadas. La prueba nueva
  de CLI reveló escritura de `__pycache__` durante `check`; se corrigió y pasó la
  suite completa después.
- `python scripts/install.py plan --root . --providers codex`: produjo informe JSON;
  este uso reveló y permitió cerrar el caso de raíz del kit igual a raíz del producto.
- README.html se regeneró con Markdown 3.8.2 de la caché local; no se descargó nada.
- Windows AMD64 y `kicad-cli 10.0.6` detectados. El enlace winget a uv existe, pero
  ejecutarlo desde este entorno dio `Access is denied`; por eso no se hizo `apply`
  completo ni se afirmó conexión MCP en una instalación nueva.

Las pruebas de bootstrap usan copias temporales bajo `.kit-cache`. No se instaló nada
global ni se tocó un repositorio de producto. No se creó commit. Los cambios siguen
«Sin publicar»: no se incrementó kit.json ni se reemplazó el ZIP de la versión 1.4.0.
Falta validación de instalación completa con uv ejecutable, sesiones autenticadas y
KiCad macOS/Linux. Tampoco se verificó fabricación o funcionamiento eléctrico.

**Seguimiento del mismo día:** la [prueba completa y comparación MCP](2026-10-23-mcp-comparison.md)
logró ejecutar uv en una copia aislada, encontró y corrigió un fallo del primer build
de contexto, y verificó instalación, smoke y repetición en Windows. Sustituye el
pendiente de instalación completa de este cierre inicial; continúan pendientes las
sesiones autenticadas y las demás plataformas.
