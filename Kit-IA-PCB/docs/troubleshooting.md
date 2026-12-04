# Solución de problemas

## Problemas al empezar

| Lo que pasó | Qué hacer |
| --- | --- |
| No tengo una aplicación de IA instalada | Abrí [Instalar tu agente](../README.html#instalar-tu-agente), elegí una sola e iniciá sesión. Después cerrá la ventana anterior y volvé a INICIAR.cmd. |
| El menú está vacío | Si usás una extensión de VS Code, abrí la carpeta del producto y su panel. Si usás consola, reiniciá INICIAR después de instalar tu aplicación. |
| Windows no tiene su instalador de aplicaciones | Instalá [App Installer de Microsoft](https://apps.microsoft.com/detail/9nblggh4nns1). Cerrá la ventana anterior y repetí INICIAR.cmd. |
| Rechacé instalar VS Code o Git | Podés continuar con consola o escritorio. Para volver a ofrecerlo, ejecutá INICIAR.cmd o el helper de [instalación opcional](../README.html#instalar-solo-el-editor-y-las-extensiones-con-aceptacion). Sin Git se omite el historial local. |
| El helper dice «Falta aceptación» | Revisá su salida con `-DryRun`; agregá `-AcceptInstall` sólo si aceptás las aplicaciones enumeradas. En una sesión de agente, comunicá tu elección y aceptación. |
| Uso una app de escritorio pero no encuentra KiCad | Verificá la carpeta/entorno de esa sesión. Una copia Git, WSL o entorno remoto requiere su propia configuración; pedí el diagnóstico del mensaje de inicio. |
| Falló una descarga o instalación | Conservá el mensaje, comprobá la conexión a Internet y consultá si el error indica un permiso o programa faltante. Si persiste, compartí el mensaje para pedir ayuda; no compartas contraseñas ni claves. |
| Mi aplicación pide confianza o acceso | Comprobá que muestre la carpeta de tu producto. Si el aviso no es claro, pedí que te expliquen su texto antes de aceptarlo. |
| Quiero retomar el trabajo | Seguí [Después de INICIAR](../README.html#despues-de-iniciar-empezar-o-retomar) y escribí «Retomá el proyecto» en tu aplicación. |

Si la ventana indica que los archivos quedaron preparados, conservá la carpeta: no hace
falta borrarla para pedir ayuda. El mensaje puede incluir un archivo de registro con
detalles técnicos que el agente puede revisar.

## Diagnóstico técnico

| Situación | Acción |
| --- | --- |
| Falta uv/KiCad | iniciar.ps1 -InstallSystem o instaladores oficiales |
| No hay winget | App Installer de Microsoft; alternativa instalación oficial manual |
| No aparecen MCP/skills | Reiniciar desde raíz y revisar confianza del cliente |
| Codex hooks pendientes | /hooks; revisar/confiar la definición |
| MCP no conectado | doctor, context preflight, smoke y panel MCP del cliente |
| Graphify sin grafo | context.py build antes de usarlo |
| CRG ocupado | Publicación transaccional; si vence timeout, comprobar procesos y repetir |
| Prompt sin preflight | Revisar trust/activación y preflight.json; ejecutar preflight.py primero |
| Cascade sin MCP | Fusionar adapters/windsurf-mcp.json en configuración de usuario |
| OpenCode no carga plugin | Verificar API/versión y aplicar preflight obligatorio de AGENTS.md |
| Context lock existente | Comprobar proceso; retirar sólo tras una caída |
| Modelo sin acceso | Elegir disponible en .pcb-kit/models.json y repetir init; herencia como respaldo |
| JSONC/conflicto | Conservar y fusionar namespace específico, sin reemplazar archivo entero |
| Cambió de PC/carpeta | Repetir iniciador; no copiar .pcb-local/grafos |
| GUI no muestra cambios | Guardar trabajo propio y reabrir; un escritor por archivo |
| KiCad en otro sitio | PCB_KICAD_CLI con ruta al ejecutable y repetir init |
| ERC/DRC falla | Corregir informe; no silenciar ni llamar verificado al candidato |
| BOM/posición rechazada | Adaptar headers/MPN/origen/lado/rotación al proveedor |
| Acentos ilegibles en mensajes del kit | Usar 1.2.0 o posterior: scripts en UTF-8 y hooks con JSON ASCII |
| Correo al fabricante incompleto | mail-draft lista askUser/completeYourself; completar y repetir |
| Orden de compra rechazada | Falta cotización registrada, mismo adjunto (--quote-mail) o autorización |

Los servidores locales requieren ejecución local. Un chat web sin herramientas o puente
no puede acceder a KiCad sólo por copiar el kit. La primera descarga necesita red;
los índices posteriores se extraen localmente. Logs: .pcb-local/install-logs.
