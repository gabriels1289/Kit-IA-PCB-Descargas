# Instalación interrumpida y reanudación — 2026-10-26

## Ensayo

Se creó un producto nuevo en `.kit-cache/install-offline-20261026/product`,
con una copia del kit y un `.mcp.json` personal previo. Un primer `apply` con
`UV_OFFLINE=1` y caché vacía devolvió 2 al preparar KiCad MCP. Se comprobó que
no había creado `.pcb-kit/project.json` y que el archivo personal conservaba
sus bytes. Los entornos parciales quedaron locales para poder reanudar.

Con la caché poblada de la prueba anterior, también con `UV_OFFLINE=1`, uv
instaló los tres entornos y se construyeron ambos índices. En esa primera
reanudación, smoke agotó los 45 segundos de CRG; KiCad y Graphify sí conectaron.
Se conservaron `first-smoke.json` y `first-smoke-crg.log` antes de repetir.
Un nuevo `apply` sin la suite concurrente terminó 0, `verify` terminó 0 y el
plan mostró `fileChanges=[]`. El servidor personal se conservó y no se creó
Git. No se amplió el timeout ni se añadieron reintentos automáticos.

## Corrección encontrada

`str(TimeoutError())` estaba vacío, por lo que smoke publicaba `error=""`.
Ahora registra `errorType`, usa el nombre de la excepción si falta un mensaje
y añade `timeoutSeconds=45` cuando corresponde. El informe sigue marcando
fallo y continúa comprobando los demás servidores; conserva el traceback.

Una prueba de comportamiento cubre el timeout vacío y la continuación de
Graphify. Otra simula una descarga fallida a mitad de las dependencias y
comprueba que el reintento reutiliza lo completado sin alterar configuración
personal antes de poder finalizar.
Después del ajuste de smoke pasaron las 54 pruebas del módulo `tests.test_kit`.

La revisión del caso incompatible encontró que `apply` y `repair` podían
terminar con código 0 y estado WARNING si faltaba KiCad, mientras `verify`
devolvía fallo. Los tres modos ahora marcan `kicad=ERROR` y terminan con 2
si la CLI falta, es incompatible o falla al consultar su versión. Los modos
de inspección conservan la advertencia para que pueda revisarse el plan.
Una salida de versión aparentemente válida no se acepta si su comando falló.
En la copia de prueba se usó temporalmente un ejecutable que falla al consultar
`version`: `apply` devolvió `2 / ERROR`. Al volver a KiCad real devolvió
`0 / OK`; se conservó el servidor personal y no se creó Git.

## Alcance

La prueba usa uv existente con acceso permitido para ejecutarlo, sin modificar
su instalación global. `UV_OFFLINE=1` acota el gestor de paquetes; no equivale
a una captura de todo el tráfico del equipo. Los logs y los scripts de ensayo
viven bajo `.kit-cache`. Continúan pendientes versiones incompatibles, permisos
no recuperables y pruebas de instalación en Linux/macOS reales. No se entregó
una versión ni se creó commit.
