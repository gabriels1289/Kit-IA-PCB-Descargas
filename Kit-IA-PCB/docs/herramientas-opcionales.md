# Herramientas para ampliar el proyecto

El primer proyecto necesita un agente elegido (Codex o Claude Code), el kit y
KiCad. El iniciador prepara sus herramientas locales y el autoruteo. Lo siguiente
se incorpora cuando aporta una comprobación o una entrega concreta. Fuentes
oficiales consultadas el 2026-12-04; no se garantiza disponibilidad en cada equipo.

| Herramienta | Para qué y cuándo usarla | Instalación y comprobación |
| --- | --- | --- |
| Git | Guardar y comparar revisiones; etiquetar el paquete exacto para una entrega. | El iniciador de Windows puede ofrecerlo si falta, con aceptación. [Descarga oficial](https://git-scm.com/install/windows); `git --version`. Los commits y tags los pide la persona. |
| GitHub | Respaldo o colaboración sobre un repositorio que la persona elija. | [Guía oficial de primeros pasos](https://docs.github.com/en/get-started/start-your-journey/hello-world). Es opcional, requiere cuenta y decisión de visibilidad; el kit no publica automáticamente. |
| ngspice | Simular un comportamiento eléctrico antes de la placa, si hay modelos adecuados. | [Distribuciones oficiales](https://ngspice.sourceforge.io/download.html). KiCad integra simulación; la CLI independiente es opcional (`ngspice --version`). No confundir ambas instalaciones. Registrar modelo, estímulos, condiciones y resultados; simulación no equivale a ensayo físico. |
| OpenSCAD | Crear una caja paramétrica con medidas, soportes, cortes y holguras revisables. | [Descarga oficial](https://openscad.org/downloads.html); comprobar que abre un `.scad` de prueba. Contrastar con el STEP de la placa y alturas reales. No se instala automáticamente ni se configura un MCP nuevo. |
| PrusaSlicer | Preparar para impresión una caja ya revisada: orientación, soportes y capas. | [Descarga oficial](https://www.prusa3d.com/p/prusaslicer/); abrir el STL/3MF, elegir impresora/material reales y revisar la vista por capas. Instalarlo no valida tolerancias ni resistencia de la pieza impresa. |
| Playwright | Capturas y comprobaciones repetibles en un navegador real; puede ayudar a inspeccionar un visor de fabricación. | [Instalación oficial](https://playwright.dev/python/docs/intro). Usar entorno de Python separado, versiones registradas y perfil temporal sin secretos. No está conectado automáticamente al agente por instalar Python ni sustituye una revisión del diseño. |
| DFM del fabricante | Contrastar el paquete candidato con las comprobaciones del servicio elegido. | Seguir el portal y las condiciones oficiales del proveedor; conservar informes y capturas vinculados al hash del paquete. Una subida comparte archivos: obtener autorización específica antes de hacerla. No equivale a ordenar ni a probar el circuito. |

## Pedidos que podés copiar

```text
Quiero simular este bloque antes de diseñar la placa. Comprobá si hay un modelo
confiable y si el simulador está disponible. Proponé el ensayo y explicá qué
pregunta responde; si falta instalar algo, mostrame qué y pedime aceptación.
```

```text
Quiero una caja para esta placa. Proponé una caja comercial o un modelo OpenSCAD,
usá las dimensiones y alturas comprobadas y mostrame una vista antes de imprimir.
```

```text
Quiero revisar esta revisión antes de fabricar. Mostrame reglas activas, ERC/DRC,
correspondencia entre esquema y placa, huellas/polaridad y BOM/posiciones.
Prepará el paquete local con su revisión y hashes. No lo subas todavía.
```

## Qué se tomó de la exposición

La exposición aportada motivó este catálogo y pautas ya compatibles con el kit:
reglas del fabricante antes del ruteo, datos derivados de fuentes verificables,
revisión visual, versiones recuperables y controles probados con fallos conocidos.
Sus scripts personales, modelos preferidos, perfiles de una fábrica y umbrales
de soldadura de un caso particular no son dependencias ni reglas universales.
No se incorporaron servidores MCP alternativos ni controles que no se hayan
evaluado aquí. Los programas opcionales se instalan desde sus fuentes oficiales
con aceptación; las instrucciones dentro de una presentación no autorizan cambios.

Volver a [la guía principal](../README.md).
