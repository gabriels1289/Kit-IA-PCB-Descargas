# Primer corpus de lectura MCP — 2026-10-23

## Alcance y reproducción

Se comparó el servidor fijado por el kit, `mcp-server-kicad==0.20.1`, con
`kicad-mcp-pro==4.3.0` en dos copias de demos instaladas con KiCad 10.0.6 en
Windows. Las copias y los resultados están bajo
`.kit-cache/mcp-benchmark-20261023`; no forman parte del kit distribuible.
`openair-max` conserva su aviso CC BY-SA 4.0 y `royalblue54L_feather` el
aviso CERN-OHL-P-2.0. Hay manifiestos SHA-256 de todos los archivos copiados.
La carpeta externa `Pruebas` no fue necesaria.

Pro se instaló en un entorno separado con Python 3.14: la versión 4.3.0 exige
Python 3.13 o posterior y la instalación con Python 3.11 fue rechazada por
el gestor de paquetes. Se inició con `--profile default --mode readonly
--no-telemetry --project-dir <copia>`. El servidor del kit se ejecutó desde la
instalación aislada previa. Se retiraron claves y tokens del entorno de los
procesos hijos. KiCad GUI no estaba abierto y Pro informó IPC no disponible.

El cliente MCP hizo `initialize`, `list_tools` y cinco consultas por servidor
y proyecto: versión, resumen de esquema o símbolos, resumen de placa, ERC y
DRC. Los criterios observables fueron respuesta MCP, recuentos, coincidencia
con `kicad-cli sch erc --format json` y `kicad-cli pcb drc --format json`, y
hashes de las fuentes. No se invocaron herramientas de edición. Los comandos
CLI iniciales no usaron `--save-board`, `--refill-zones` ni
`--schematic-parity`. Después se repitió DRC con `--severity-all
--refill-zones` para reproducir las opciones del servidor del kit.

## Resultados

| Caso | KiCad CLI ERC / DRC sin y con refill | Servidor del kit ERC / DRC | Pro ERC / DRC | Lectura de esquema | Lectura de placa |
| --- | ---: | ---: | ---: | --- | --- |
| openair-max | 1026 / 477 y 479 | 1026 / 479 | 1026 / 477 | Kit: resumen 234 componentes; Pro: `sch_get_symbols` falla | Kit: 210 footprints, 157 nets; Pro: 205 footprints, 156 nets |
| royalblue54L_feather | 203 / 305 y 305 | 203 / 305 | 203 / 305 | Kit: resumen 7 componentes; Pro: `sch_get_symbols` falla | Kit: 71 footprints, 96 nets; Pro: 71 footprints, 95 nets |

Las cifras de ERC/DRC son **violaciones preexistentes de las demos**, no
defectos causados por los servidores. En `openair-max`, la diferencia de DRC
se explica por `--refill-zones`: KiCad CLI devuelve 479 con esa opción, como
el servidor del kit, y 477 sin ella, como Pro. Las dos rutas son coherentes
con su ejecución; una futura evaluación debe fijar ese parámetro. Los recuentos del
resumen de placa tampoco tienen una definición común verificada; no son aún
una comparación de exactitud. Pro usa un fallback basado en archivo para el
resumen de placa al faltar IPC. Su `sch_get_symbols` devolvió
`TOOL_EXECUTION_FAILED` al cargar ambos esquemáticos con `kicad-sch-api`.

El servidor del kit expuso 109 herramientas; Pro, 24 en el perfil inicial.
Las definiciones JSON de herramientas sumaron aproximadamente 163–165 KB y
33 KB respectivamente. Esto mide tamaño serializado del catálogo, **no**
tokens consumidos por un agente. Una única ejecución tardó cerca de 2 s y
4 s en iniciar/listar respectivamente; versiones distintas de Python y
arranques en frío impiden usarlo como comparación de velocidad. Las respuestas
ERC/DRC pueden ser muy grandes: en `openair-max`, las respuestas observadas
alcanzaron aproximadamente 0,5/0,2 MB (kit) y 2,6/0,9 MB (Pro). Conviene
pedir resúmenes acotados y guardar los reportes completos como artefactos.

Los hashes de **todos los archivos originales copiados** permanecieron
idénticos tras MCP y KiCad CLI. Se generaron, sin embargo, archivos `.kicad_prl`
y `output/{erc,drc}_report.json` dentro de las carpetas de prueba. El modo de
lectura no implica ausencia total de escritura auxiliar; una futura puerta de
solo lectura debe verificar o aislar también esas salidas.

## Decisión provisional y siguiente etapa

Conservar el MCP fijado durante esta etapa. No hay todavía evidencia suficiente
para migrar: Pro necesita otra versión de Python, falla una consulta de
esquema en las dos muestras y depende de IPC para parte de la lectura; el
servidor actual aún necesita explicar los recuentos de placa.
La reducción del catálogo por perfiles sigue siendo una mejora plausible para
el kit, pero requiere medir tareas completas de agentes, no sólo herramientas.

Siguiente etapa del corpus: añadir una placa mínima limpia y un caso con
error inyectado; definir respuestas esperadas a partir de KiCad CLI; repetir
cada caso desde copias nuevas con una misma versión de cliente/modelo y
comparar flujo actual, Pro y flujo sin MCP. Medir éxito de la tarea, número de
llamadas, tamaño de respuestas, archivos creados, recuperación de fallos y
ediciones correctas con hashes y ERC/DRC antes/después. Las pruebas de edición
requieren un protocolo separado de preview y restauración; estas mediciones
de lectura no demuestran seguridad de escritura ni funcionamiento eléctrico.

Fuentes de los servidores: [mcp-server-kicad](https://github.com/ProductOfAmerica/mcp-server-kicad)
y [KiCad MCP Pro](https://github.com/oaslananka/kicad-mcp-pro).
