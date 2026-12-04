# Procedencia de las capturas

Capturas reales tomadas el **2026-12-04**, en Windows, con **VS Code 1.149.0 x64**.
Se usó una copia del kit dentro de un producto de demostración bajo `.kit-cache`,
un perfil de VS Code aislado y un directorio de extensiones temporal. No se usaron
cuentas ni conversaciones personales. No son imágenes generadas ni maquetas de UI.

| Archivo | Acción que muestra | Alcance |
| --- | --- | --- |
| `01-vscode-carpeta.png` | Carpeta Mi-Destellador abierta desde VS Code. | El producto contiene el kit como subcarpeta. |
| `02-codex-extension.png` | Ficha instalada de `openai.chatgpt`, editor OpenAI. | Versión 26.1123.101703; instalar no equivale a iniciar sesión. |
| `03-claude-extension.png` | Ficha instalada de `anthropic.claude-code`, editor Anthropic. | Versión 2.1.336; instalar no equivale a conectar sus herramientas. |
| `04-terminal-preparacion.png` | Ejecución real repetida de bootstrap sin `--install`. | Cero archivos nuevos porque la copia ya estaba preparada. No prueba MCP ni instalación completa. |

Las extensiones se instalaron realmente en el perfil temporal mediante la CLI de
VS Code (`--user-data-dir`, `--extensions-dir` y `--install-extension`), no en el
perfil personal. La captura se obtuvo con Playwright 1.58.0 conectado por CDP a
esa instancia de VS Code. La UI está en inglés; la guía explica los mismos pasos
en español. No se retocaron los píxeles ni las salidas. En PowerShell se configuró
un prompt corto `PS Mi-Destellador>` antes de ejecutar el comando para no mostrar
la ruta del perfil de Windows.

La copia usada para estas cuatro capturas se preparó desde el kit base 1.7.0 con
el bootstrap que conserva el mismo comando en 1.8.0. El nuevo menú de instalación
opcional tiene sus propias pruebas; estas imágenes no muestran ese menú ni una
instalación completa por winget. No se capturaron sesiones autenticadas ni se
validó una conexión del kit desde apps de escritorio o agentes web.

## Cómo renovarlas

1. Exportar el kit y extraerlo en un producto de prueba bajo `.kit-cache`.
2. Abrir ese producto con un perfil/directorio de extensiones temporal de VS Code.
3. Instalar sólo las dos extensiones oficiales en ese perfil, sin iniciar sesión.
4. Capturar la carpeta, ambas fichas y la ejecución real en terminal. Si se usa
   `--remote-debugging-port`, cerrar después la instancia para retirar ese puerto.
5. Revisar cada imagen para descartar ventanas vacías o datos personales; registrar
   versiones, comando, alcance y hashes en `manifest.json` y actualizar la guía.

Las imágenes viajan dentro del ZIP, por lo que README.html puede mostrarlas sin
Internet conservando la estructura extraída. Para compartir un único archivo,
abrirlo en el navegador e imprimirlo como PDF.
