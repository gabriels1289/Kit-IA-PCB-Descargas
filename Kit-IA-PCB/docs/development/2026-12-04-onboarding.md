# Inicio guiado y aprendizajes de revisión

Fecha: 2026-12-04. Mantenimiento del kit. No se inicializó su carpeta padre ni
se modificaron diseños del proyecto aportado. Sin commits, cambios de identidad
Git, publicación ni envíos a fabricantes durante la implementación inicial.

## Entrega en master

Por pedido posterior de la persona, se prepara el commit de la versión 1.8.0 y la
integración en master conservando los cuatro commits previos de UAMES. El changelog
incluye ahora esos cambios en la entrega. Se versionan sólo la configuración y los
registros de memoria requeridos por rules/memory.md; los datos operativos locales,
cachés y paquetes de dist conservan sus exclusiones. El ZIP y manifiesto de 1.8.0
se regeneran localmente con las fuentes finales. No se publica en el remoto.

## Resultado

README con pasos para principiantes, mensajes copiables, resultados esperados,
capturas reales, Git y continuidad. Codex de OpenAI y Claude Code de Anthropic
tienen rutas de extensión, CLI, escritorio y navegador. Escritorio/web se documenta
con fuentes oficiales y queda pendiente de validación autenticada.

INICIAR.cmd ofrece el helper Windows setup-workspace.ps1: selección de interfaz,
detección de faltantes y aceptación de una lista antes de instalar VS Code,
extensiones oficiales y Git. Dry-run no instala; la ruta no interactiva exige
AcceptInstall. CI, entrada redirigida, NoAgent, SkipInstall y DryRun omiten la oferta.
Sin Git y sin aceptación de instalarlo, continúa sin historial. El bootstrap/MCP
mantiene su interfaz. Las CLI de las IA se instalan aparte.

## Evidencia consultada y aplicación

Se leyeron en solo lectura las sesiones del proyecto de fuente aportado y el HTML
de la exposición. Se generalizaron observaciones; no se trasladaron circuitos,
datos privados, fotos, scripts personales ni la memoria privada del producto.

| Sesión del proyecto aportado | Aprendizaje y aplicación |
| --- | --- |
| 20261103T180556435233Z y 20261103T184050521281Z | Revisar reglas/exclusiones antes de interpretar DRC cero. La resolución de redes antiguas ya estaba en 1.7.0: no se duplicó; se amplió la guía de adopción. |
| 20261106T130022687558Z y 20261127T141935363169Z | Copiar subcarpetas, hojas y bibliotecas locales al candidato. Corrección adaptada con confinamiento de rutas, rechazo de enlaces y conservación de candidatos existentes; pruebas añadidas. |
| 20261107T212232327252Z | Cambiar esquema antes de PCB deja diferencias intencionales de paridad. Se documenta el límite; no se debilitó apply ni se autorizan escrituras directas para evitarlo. |
| 20261128T222128004703Z | Visores sin modelos no confirman todos los centros/giros. Se exige cotejar geometría y registrar pendientes. |
| 20261130T112401554028Z | Separar variantes/paquetes y su evidencia; no extender DFM a un paquete modificado. |

De la exposición se incorporaron Git, herramientas opcionales, metalizado
explícito, soldabilidad según proceso y pin→pad del módulo exacto. No se copiaron
sus permisos, reparto de modelos, afirmaciones comerciales, scripts ni umbrales.
El proveedor mantiene sus límites con fuente; un DFM externo no certifica el
funcionamiento eléctrico. No se incorporaron canales de mensajería.

## Validación

- `python -m unittest discover -s tests -p test_kit.py -q`: 71 pruebas, OK, dos
  omitidas por condiciones del entorno. Incluye subcarpetas, bibliotecas y rechazo
  de enlace cuando Windows permite crearlo.
- `python -m unittest discover -s tests -p test_workspace_setup.py -v`: siete pruebas
  de aceptación, dry-run, faltantes/repetición, elección de proveedor y errores.
  PowerShell real con gestores/comandos de instalación sustituidos y entrada
  real bajo CI que omite instalaciones; no instala programas del sistema.
- Prueba real bajo .kit-cache/tutorial: exportación/extracción, bootstrap dry-run,
  preparación sin dependencias para Codex/Claude y repetición sin cambios. Sin Git.
  Perfil temporal de VS Code con instalación real de ambas extensiones; versiones
  y procedencia en el manifiesto de capturas.
- Helper real con Editor both + IncludeGit + DryRun: sin faltantes en este equipo
  y sin cambios de instalación.
- HTML regenerado, imágenes/enlaces locales y presentación de escritorio/móvil
  revisados; exportación ZIP/manifiesto contrastada al preparar la entrega.

## Límites

Winget se prueba con sustitutos; no se desinstaló VS Code/Git del equipo para
reinstalarlos. Las capturas de extensiones no demuestran autenticación ni conexión
MCP. La terminal muestra preparación sin dependencias, no instalación completa.
Web/escritorio y equipos sin aplicaciones necesitan ensayos adicionales en esos
entornos. Se entrega guía paso a paso, no un video grabado.

stage conserva recursos bajo hardware; las bibliotecas con rutas externas se
resuelven aparte. apply conserva el rechazo de nuevas diferencias de paridad:
no se implementó una excepción general para cambios entre etapas.
