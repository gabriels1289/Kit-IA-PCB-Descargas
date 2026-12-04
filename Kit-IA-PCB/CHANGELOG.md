# Historial de cambios

Este archivo registra las versiones del Kit-IA-PCB, de la más reciente a la más antigua.
La versión vigente se declara en [kit.json](kit.json). Las fechas usan el formato AAAA-MM-DD.
Los detalles de pruebas y cierres de mantenimiento viven en [docs/development](docs/development).

Para mantener el historial, registrar los cambios pendientes en «Sin publicar» y, al
preparar una entrega, trasladarlos a una entrada con versión y fecha. Usar tres números:
mayor para cambios incompatibles, menor para nuevas funciones compatibles y parche para
correcciones o documentación. Actualizar juntos kit.json, README.md, README.html y el ZIP.
Conservar las entradas y paquetes de versiones anteriores.

## Sin publicar

Sin cambios pendientes.

## [1.8.1] — 2026-12-04

- Instrucción de descarga simplificada: «Descargá el ZIP del kit» enlaza directamente
  al ZIP público de esta versión. HTML y paquete actualizados juntos.
- Portada pública basada en el README completo del kit, con enlaces e imágenes
  adaptados a su ubicación en el repositorio de descargas.
  [Cierre y verificación](docs/development/2026-12-04-readme-distribution.md).
- Distribución pública separada para estudiantes: portada de inicio, ZIP 1.8.0 y
  manifiesto; repositorio archivado para impedir interacciones y escrituras.
  [Cierre de publicación](docs/development/2026-12-04-public-distribution.md).

## [1.8.0] — 2026-12-04

- UAMES: un archivo versionado por registro (sin conflictos entre ramas), `note`, `brief`,
  `hash`, `forget`, hooks para todos los clientes compatibles, aviso `pre-commit` y comandos de
  hooks relativos (sin rutas de la máquina).

- README para principiantes con pasos, resultados esperados, mensajes para copiar,
  capturas reales y reanudación. OpenAI/Codex y Anthropic/Claude en extensión,
  CLI, escritorio y web, con el alcance de verificación indicado.
- INICIAR ofrece VS Code, extensiones Codex/Claude y Git faltantes en Windows:
  muestra la lista y pide aceptación. Helper con dry-run y aceptación explícita;
  evita reinstalar lo detectado y omite la oferta en automatización.
- Guía de Git/GitHub y catálogo opcional de ngspice, OpenSCAD, PrusaSlicer,
  Playwright y DFM, desde la exposición aportada y fuentes oficiales.
- Aprendizajes de revisión: `pcb_edit.py stage` conserva proyectos en subcarpetas,
  tablas y bibliotecas locales; rechaza enlaces y candidatos existentes.
  Pautas sobre reglas DRC activas, paridad pendiente, variantes de entrega y visores
  sin modelos. Se conserva la puerta de edición/fabricación.
- Entrevista y revisión: metalizado de agujeros, soldabilidad manual y pin→pad del
  módulo exacto, sin imponer umbrales ni perfiles particulares a otros productos.
- HTML adaptable a capturas y ZIP 1.8.0 con imágenes y manifiesto.
  [Evidencia, pruebas y límites](docs/development/2026-12-04-onboarding.md).

## [1.7.0] — 2026-11-05

- Placas de KiCad 7 a 9 (redes numéricas): `layout_pcb.py` resuelve `(net N)` y `(net N "nombre")` con la tabla del
  encabezado, trata la red 0 como «sin red» y lee la referencia en `fp_text` de formatos antiguos. Antes `ipc.py` no
  aplicaba las corrientes declaradas por red y un `defaultSignal` marcaba todas como verificadas. Pruebas con placa antigua.
- `adopt.py inspect|copy`: auditoría de solo lectura de un proyecto ya iniciado (formato, redes, archivos fuera de
  `hardware/`) y copia a `hardware/` sin sobrescribir ni tocar los originales; guía en `docs/existing-project.md`.
- IPC-2221: `ipc.py norm` carga de la norma (1998 y borrador de la 2221B) la separación por tensión, el anillo mínimo y el
  ancho mínimo con su fuente; tabla en `templates/project/docs/compliance/ipc2221-tables.json`. Matriz de cobertura de DFM en
  `docs/ipc-2221-cobertura.md` (verificado por código 18 % → 32 % de 38 requisitos).
- `ipc.py check` comprueba el acceso de prueba (§3.5.4.1): la persona declara `testAccess` en `net-requirements.json`; con `all` o
  `strategic` exige un punto de prueba o agujero pasante por red y un diámetro mínimo (0,9 mm; 0,6 mm bajo 7700 mm2).
- `ipc.py check` exige también las reglas DRC de borde de cobre, separación entre agujeros, diámetro de vía, texto y
  serigrafía (cada una con límite, origen y fuente) y mide la relación espesor/agujero (≤ 5:1, Tabla 5-1). Los proyectos
  con `ipcClass` verán esas filas pendientes hasta registrar los límites (`ipc.py norm --write` carga los de la norma).
- Regla de etapa 2 (`rules/stages.md`): código de parte (MPN independiente del vendedor; DKPN/LCSC son del vendedor y
  nunca se inventan) y, para piezas o módulos sin datos, preguntar a la persona si los aporta o se buscan en internet
  (fuente del fabricante primero) y validarlos con ella antes de usarlos.
- `pcb_edit.py`: la comparación de hallazgos ignora el detalle entre paréntesis de «huella faltante», para que asignar una
  huella no cuente como hallazgo nuevo.

## [1.6.0] — 2026-10-30

- Esquemáticos legibles: hojas jerárquicas cuando el circuito crece o el detalle lo amerita, y cables antes
  que etiquetas (éstas quedan para buses, alimentación, cruces excesivos y para nombrar cada red). Regla en
  `rules/stages.md`; `layout.py metrics` informa cables, etiquetas y hojas hijas.
- Orientación en la placa: los componentes de un mismo tipo (misma huella) comparten eje, todos verticales o
  todos horizontales; girar 180° es libre y se hace si simplifica el camino; salir del eje cuesta
  `uniformPenaltyMm` (2,5 mm por defecto, antes 0,4 por ángulo). Sigue siendo una preferencia, no una regla.
- `pcb_edit.py` admite archivos nuevos en el plan (hojas hijas) y `ipc.py` reconoce redes declaradas con o sin
  prefijo de hoja jerárquica.

## [1.5.0] — 2026-10-28

- Normas IPC aplicadas y verificables (`scripts/ipc.py`): clase 1/2/3 registrada por la persona; ancho de
  pista por corriente con la ecuación de IPC-2221 §6.2 contra la placa; límites con origen y fuente
  contra las reglas de KiCad y lo medido (anillo anular, agujero, pista, separación); separación por tensión
  sólo con tabla con fuente; llenado de `docs/compliance/matrix.csv` y puerta de etapa: `stages.py approve pcb`
  se niega con filas pendientes. Los valores de tablas IPC no se cargan de memoria. Plantillas
  `net-requirements.json` y `limits.json`.
- Calidad de layout medible (`scripts/layout.py`, `layout_pcb.py`, `layout_sch.py`, `sexp.py`): métricas
  de cobre, vías, segmentos, giros y desvíos; simplificador de pistas (fusión de tramos y rectas o
  diagonales sólo si respetan separación, keepouts y contorno, y si DRC con zonas rellenadas y la
  conectividad no empeoran); evaluación de orientación de cualquier pieza de dos o más pads contra la geometría real (patio, contorno y keepouts; umbral de ganancia por clase; conectores, módulos, interruptores y bloqueadas excluidos con su razón)
  (la orientación uniforme pasa de regla a preferencia con peso); posicionamiento de referencias y
  valores del esquemático con medidas de texto calibradas contra el SVG de KiCad. Perfil opcional
  `docs/design/layout-profile.json`. Pruebas A–I en `tests/test_layout.py`; caso J en
  `tests/evaluation/layout_real.py` ([informe](docs/development/2026-10-28-layout-quality.md)).
- Autoruteo incluido en la instalación: Java 25 (Temurin) y Freerouting 2.5.0 con sumas
  fijadas en `kit.json` (`router`), instalados bajo `.pcb-local/tools/router` y expuestos
  al MCP de KiCad por `PATH`, `JAVA_HOME` y `FREEROUTING_JAR`. `bootstrap.py doctor`
  informa su estado. Las reglas indican usar `autoroute_pcb` sin pedir permiso. El
  arnés de punta a punta admite `--resume-from`.
- `pcb_edit.py stage` prepara la carpeta candidata; la puerta de edición ordena también los
  ítems de cada aviso. Sección de trabajo con planes de suscripción en `rules/stages.md`.
  La evaluación de punta a punta se completó hasta un candidato de fabricación.
- Diseño por etapas validadas por la persona (`rules/stages.md`, `scripts/stages.py`):
  esquemático, componentes, simulación opcional, placa y cierre, con estado en
  `requirements.json` y rechazo de saltos. Lista de componentes con ciclo de vida y
  reemplazos (`docs/design/COMPONENTS.md`), reglas de disposición (bornes hacia afuera,
  orientación y textos legibles) y presentación HTML de cierre.
- Campo LCSC en la BOM del candidato y ejemplo de mapeo de BOM/posiciones para un
  proveedor que use ese catálogo. Campo `cad: "kicad"` reservado en `project.json`.
  Decisión: EasyEDA no se incorpora (sin interfaz de línea de comandos ni MCP oficial;
  ver [análisis](docs/development/2026-10-28-stages-lcsc-cad.md)); se mantiene un kit por proyecto.
- Evaluación de punta a punta con un circuito mediano
  ([informe](docs/development/2026-10-28-endtoend-evaluation.md)). Corrige la puerta de
  edición, que rechazaba placas con conexiones sin rutear por UUID volátiles de KiCad, y
  añade `pcb.py backup` en lugar de comandos de shell sueltos.
- README y README.html describen las etapas y el campo LCSC. Regla de coherencia de
  cálculos entre esquema, notas y documentos (cota de peor caso con tolerancias).
- Limpieza de seguimiento: se retira el prompt de reanudación transitorio y el handoff
  refleja que el ensayo de cierre/procedencia terminó sin adoptarse.
- Candidato autónomo de fabricación completado en 458,27 s y contrastado con
  KiCad/pcbnew: cero ERC/DRC/paridad, BOM/posiciones y ZIP íntegros. Inspección
  independiente detecta nota de corriente inconsistente; tolerancias mecánicas
  permanecen pendientes. Oráculo de contorno corregido con resultado previo intacto.
- Cierre de decisiones técnicas y candidata acotada de cierre/procedencia
  preparada sin adoptar; su nueva prueba externa quedó rechazada por revisión
  automática por alcance del permiso. Arneses de auditoría/render locales y
  reconocimiento de `is_error` en el flujo instalado, sin nuevas dependencias del kit.
- Repetición ciega de memoria autorizada y completada: doce respuestas válidas
  con igual exactitud con/sin UAMES; menos llamadas y ninguna ventaja de tiempo
  demostrada. Revisión offline completa de las siete capas Gerber y tres PDF,
  con dependencias aisladas del kit y fuentes del candidato intactas.
- Cierre de decisiones técnicas con evidencia y límites: corrida de memoria
  restringida sin respuesta, ejecución externa rechazada por revisión automática,
  inventario local de capas/PDF y tolerancia de taladro aún sin aprobar.
- Evaluación de memoria separa seis controles válidos de selección de una ronda
  de agente invalidada por referencia accesible; arnés corregido y detención
  explícita ante cuota del cliente, sin puntuarla como fallo del kit.
- Fixture de fabricación completado por evaluador en copia separada del agente
  interrumpido: cero ERC/DRC/paridad, BOM/posiciones/hashes coherentes y revisión
  visual que detectó cables invisibles; grosor corregido y candidato regenerado.
- Handoff, prompt de reanudación y matriz provisional con límites y pendientes;
  no se aplican nuevas reglas compartidas ni se publica una versión.
- Plan de cierre de la evaluación con cinco bloques y límites externos;
  corpus ampliado a subhojas jerárquicas y preparación de tareas E1/R1 de agente.
- Seis lecturas jerárquicas y dos ediciones E1/R1 por agente completadas;
  referencia de símbolos corregida sin sobrescribir puntuaciones originales,
  plan viejo rechazado y cambio externo conservado al aplicar un candidato nuevo.
- Segunda candidata de conversación medida en ocho respuestas adicionales;
  avance de cálculos delegado y procedencia explícita comprobados, con límites
  técnicos documentados; continúa como experimento y no como regla distribuida.
- Candidata v2 probada además en tres turnos instalados: procedencia mejorada
  en la trayectoria, menos texto y ninguna mejora de tiempo demostrada;
  cierre comparativo decide no adoptar la variante completa y fija tres bloques
  restantes para terminar la evaluación técnica.
- Evaluación de experiencia y corrección con Claude autenticado: 22 respuestas
  controladas, continuidad instalada de tres turnos y comparación con/sin MCP;
  entrevista breve sigue como candidata, sin cambiar reglas distribuidas.
- Seis inventarios comparados con KiCad/pcbnew y cuatro esquemas generados
  con/sin MCP: conectividad correcta y defectos visuales documentados con capturas.
- Evaluación de producto prioriza rendimiento, experiencia y corrección; arneses
  de medición y 24 preflights registrados con cambios de documentación/código.

- Restauración KiCad comprueba todos los respaldos antes de escribir y verifica
  el snapshot final antes de informar éxito; pruebas de copia dañada y concurrencia.
- Reanudación del instalador probada con uv real en modo offline y configuración
  personal; smoke informa tipo y plazo de timeouts que antes tenían mensaje vacío.
- `apply` y `repair` también rechazan el resultado incompleto si KiCad falta o
  es incompatible; una consulta de versión fallida ya no acredita compatibilidad.
- Auditoría acotada de las 36 funciones del perfil MCP experimental de lectura;
  rutas externas y efectos auxiliares registrados como pendientes de integración.
- El bootstrap detecta cambios de configuración desde el plan y coordina
  escritores con un lock local; conserva ediciones realizadas durante descargas.
- El manifiesto de instalación registra cada archivo completado para reanudar
  fallos de escritura sin perder la procedencia de configuraciones y skills.

- Instalador asistido y tradicional con inspección, plan, aplicación, reparación y
  verificación locales; prompt único para agentes y diagnóstico estructurado.
- Preparación de MCP evita sincronizar entornos con versión y ejecutable compatibles.
- Guía, auditoría arquitectónica y pruebas de preservación en copia aislada.
- Prueba de instalación completa encontró y corrigió la pérdida del mapa de estados al
  construir contexto por primera vez; regresión automatizada. Descubrimiento del uv
  instalado mediante WinGet aunque no figure en PATH.
- Comparación actualizada de MCP PCB, riesgo de mantenimiento/licencia del servidor
  fijado y protocolo de inspección previa/posterior a escrituras en pcb-design.
- Primer corpus de lectura MCP en copias locales: comparación del servidor fijado
  con KiCad MCP Pro y KiCad CLI, con diferencias y límites documentados.
- Diagnóstico de configuración administrada pendiente: `check` advierte y `verify`
  falla hasta sincronizarla; prueba de preservación en copia y revisión transversal
  de configuración, reglas, memoria y validación.
- El snapshot de hardware permite fuentes KiCad de hasta 64 MiB sin ampliar el
  límite de indexación de contexto; hashes calculados por bloques y prueba real
  de `pcb.py check` sobre una placa que antes quedaba bloqueada.
- Validación local de CLI y hooks de Codex/Claude en copias; `verify` explica
  confianza del proyecto y aprobación de MCP/hooks pendientes en el cliente.
- Inventario priorizado de evolución transversal del kit con criterios de cierre
  para instalación, clientes, reglas, memoria, edición KiCad, MCP y entrega.
- Flujo acotado de edición KiCad preparada con plan, hashes, respaldo, validación
  ERC/DRC y restauración condicionada; guía y pruebas de fallo/concurrencia.
- Comparación exacta de hallazgos ERC/DRC antes y después de una edición: acepta
  errores previos reproducibles sin admitir violaciones nuevas; rechaza referencias
  inestables antes de escribir y conserva ambos informes.
- Reproducción del reemplazo de índice Graphify en copia nueva: operación correcta;
  el archivo de la prueba anterior mantiene una ACL inaccesible y queda bajo seguimiento.
- Prueba aislada de un perfil MCP KiCad de 36 herramientas de lectura: consultas
  básicas correctas y escritura rechazada; sin cambiar aún el adaptador predeterminado.
- La regla común aclara que las instrucciones remitidas por MCP no sustituyen
  `pcb.py check` ni la puerta de edición preparada cuando contradicen al kit.
- Corpus de tareas de agente y línea base local de lectura en una demo pequeña
  con MCP actual, perfil de lectura y Pro; sesiones de agente aún pendientes.
- Instalación completa desde ZIP de prueba generado en una copia: manifiesto
  íntegro, tres MCP en smoke/verify y segunda aplicación sin cambios.
- `pcb.py check` devuelve resúmenes acotados de ERC/DRC y rechaza informes
  incompletos, conservando los reportes originales y sus hashes.

- Mensajes del historial local sin coautoría de IA; atribución automática desactivada
  para commits y PR en la configuración local del kit. Instrucciones de mantenimiento
  exigen pedido del usuario para inicializar Git o crear commits.

## [1.4.0] — 2026-10-16

### Agregado

- UAMES local: seis ámbitos y seis tipos de registro, esquema v1, captura candidata,
  evidencia por hash, validación/aprobación separadas e historial de autorizaciones.
- Recuperación A/B acotada por dominio, señales, agente y ejecución; detalle por ID,
  condiciones/límites conservados, conflictos visibles y retiro de evidencia obsoleta.
- Deduplicación, revisiones optimistas, escritor exclusivo, snapshots y restauración
  verificable. Recuperación de corrupción sólo con autorización humana y copia íntegra.
- Transferencia explícita de formulaciones públicas aprobadas; importación candidata.
  Perfiles de revisión software/PCB/firmware y backlog estructurado de mejoras.
- Métricas de eventos, recuperación y uso con evidencia; sin atribuir ahorro no medido.
- Entrada común, instrucciones generadas y hooks existentes remiten al ciclo UAMES;
  memoria privada excluida de Git, grafos y distribución, incluso bajo docs.
- Auditoría, guía, cierre e informe de pruebas de mecanismos e integración aislada.

### Límites

- Captura y evaluación semánticas a cargo de los agentes, sin nuevos servicios/LLM.
  Pendientes sesiones autenticadas por cliente y evaluación longitudinal de eficacia.
  UAMES no acredita funcionamiento eléctrico, validación física ni certificación.

## [1.3.1] — 2026-10-11

### Mejorado

- Recorrido «Empiezo desde cero»: elegir aplicación, instalar/iniciar sesión, preparar
  carpeta, configurar y conversar. Cada paso indica acción, resultado y continuación;
  los comandos avanzados se consultan después del recorrido inicial.
- Menú con nombres de aplicaciones y pasos para continuar en VS Code. Si no encuentra
  una aplicación de consola, ofrece abrir la sección de instalación de la guía sólo
  tras elegirlo; con entrada redirigida o CI no pregunta ni abre el navegador.
- Mensajes de preparación y problemas con una siguiente acción concreta; rutas de
  ejecutables disponibles en salida detallada y registros conservados para diagnóstico.
- Bienvenida de primera entrevista con acompañamiento y opción de responder «no sé»;
  adapta preguntas a ideas ya descritas y resume avances al retomar.
- Pruebas del selector y apertura voluntaria de ayuda con navegador simulado. Copias
  de pruebas bajo .kit-cache; HTML y paquete actualizados junto con la versión.

### Pendiente

- Prueba de facilidad de uso con una persona principiante, a realizar posteriormente.
  Las comprobaciones técnicas no sustituyen esa evaluación ni sesiones autenticadas.

## [1.3.0] — 2026-10-11

### Agregado

- Inicio interactivo en Windows: después de configurar, detecta Codex, Claude Code y
  Gemini CLI en PATH y ofrece elegir una CLI configurada o continuar manualmente.
  Abre el agente elegido en la raíz explícita del producto con un prompt para iniciar
  la entrevista o retomar avances. Conserva los permisos y la confianza del cliente.
- `-NoAgent` para instalaciones desde otro agente o automatización. Dry-run, SkipInstall,
  CI y entrada redirigida no abren el menú; un fallo de instalación tampoco lo abre.
- README para principiantes: instalación de CLI/extensiones, cuentas, uso sin VS Code,
  selección entre varios agentes y comandos para empezar/retomar después de INICIAR.
  Guías oficiales consultadas el 2026-10-11; HTML y paquete regenerados.

### Compatibilidad

- El menú es local a Windows y no instala clientes de IA. macOS/Linux y otras aplicaciones
  conservan el inicio manual documentado. No se comprueba autenticación al detectar comandos.
- Los agentes que ejecuten `iniciar.ps1` deben agregar `-NoAgent`.

## [1.2.0] — 2026-10-10

### Agregado

- Correo al fabricante: `pcb.py mail-draft` genera, desde un candidato íntegro, un ZIP mínimo y
  reproducible para adjuntar (sin registros, verificación interna, perfil del proveedor ni rutas
  del equipo) y el cuerpo en español, inglés y el idioma de la empresa. El script no traduce: deja
  un marcador que completa el agente. `pcb.py mail-check` bloquea si faltan datos, traducción o
  hechos (nombre del ZIP, SHA-256, cantidad y valores en la parte traducida). No envía nada.
- Orden de compra con `--purpose order`: exige la cotización registrada, el mismo adjunto que se
  cotizó (`--quote-mail`) y una autorización declarada para ese SHA-256. Nunca incluye datos de pago.
- `mail-draft` devuelve `askUser`, con preguntas en lenguaje simple para lo que decide la persona,
  y `completeYourself`, con lo que el agente completa desde el diseño o la fuente oficial.
- Protocolo de fabricante: se pregunta al inicio de la entrevista para registrar sus parámetros
  antes de diseñar, y al terminar el diseño se documentan alternativas de fabricación y montaje en
  `docs/manufacturing/ALTERNATIVES.md`. `supplier.json` suma `services`, `contact` y `request`.
- Roles `exploracion` (en Claude se instala como `Explore`) e `investigacion` (búsqueda web sólo
  en Claude, sin enviar el diseño a terceros), generados por `init` desde `integrations/models.json`.
- Agentes para mantener el propio kit en `.claude/` y `.codex/` (`mantenedor`, `revisor`); no se
  incluyen en el ZIP y no fijan el modelo del hilo principal.

### Modificado

- Todos los scripts escriben UTF-8 y los hooks emiten JSON ASCII y leen el pedido como UTF-8. En
  Windows la salida por tubería usaba la página de códigos local y el JSON de los hooks no era
  UTF-8 válido cuando el mensaje tenía acentos.
- Un preflight sin cambios calcula un snapshot por índice y lanza menos procesos Git, con el mismo
  criterio de frescura; tras reconstruir un índice se vuelven a comprobar todos. Medido en un
  producto de prueba en Windows: de 0,75 s a 0,21 s y de 21 a 5 procesos Git por pedido.
- Los registros de comandos y los logs de KiCad guardan rutas relativas al producto, sin la
  carpeta del usuario.
- El revisor de Codex usa `gpt-6.1-sol` con esfuerzo alto por defecto; `gpt-6-astra` queda como
  elección en `.pcb-kit/models.json`.
- El `.gitignore` de cada producto excluye `releases/*-mail-*/`, que llevan datos personales.

### Compatibilidad

- Al repetir `init`, un producto existente recibe los roles nuevos, `ALTERNATIVES.md` y la regla de
  `.gitignore`. Se conservan sus `supplier.json`, `REVIEW.md`, `PLAN.md` y `models.json`: los campos
  nuevos aparecen como pendientes y su revisor de Codex mantiene el modelo que ya tenía.
- Los borradores de correo que ya estuvieran en Git siguen versionados hasta quitarlos a mano.

## [1.1.1] — 2026-10-08

### Agregado

- CHANGELOG.md con el historial de versiones y el procedimiento para futuras entregas.
- Enlace al historial desde las ediciones Markdown y HTML del README.
- Instrucción de mantenimiento para conservar versiones, fechas y cambios del kit.

### Modificado

- El exportador incluye CHANGELOG.md en el ZIP reutilizable y en su manifiesto.
- Versión y documentación de distribución actualizadas a 1.1.1.

Esta entrega modifica documentación y empaquetado; conserva el comportamiento de diseño,
instalación, hooks y preflight de 1.1.0.

## [1.1.0] — 2026-10-08

### Agregado

- Adaptadores para GitHub Copilot en VS Code y CLI, Cursor, OpenCode compatible y
  Windsurf/Cascade; definiciones MCP portátiles para otros clientes.
- README.html generado desde README.md, con navegación, comandos copiables, estilos
  adaptables a móvil e impresión y funcionamiento sin conexión.
- Preflight síncrono por prompt y por los eventos de subagentes admitidos, con resultado
  persistido, plazos y coordinación de actualizaciones concurrentes.
- Documentación de compatibilidad, ámbitos de configuración y límites por cliente.

### Modificado

- El iniciador prepara todos los adaptadores por defecto y admite aliases de Copilot.
- Los hooks ejecutan y esperan la comprobación/refresco de CRG y Graphify antes del pedido;
  en 1.0.0 recordaban refrescar antes de consultar los grafos.
- Si falla el refresco, se registra el motivo y el agente trabaja con fuentes directas.

### Corregido

- Publicación de CRG mediante SQLite backup transaccional para conservar lectores abiertos.
- Hash lógico de CRG que contempla WAL y permanece estable entre Python 3.11 y 3.14 y
  después de un checkpoint.
- Handler PowerShell de Copilot con invocación directa y rutas correctamente entrecomilladas.

Validación: 17 pruebas aprobadas, instalación aislada y actualización de ambos grafos
en las mismas sesiones MCP abiertas. [Evidencia y límites](docs/development/2026-10-08-closeout.md).

## [1.0.0] — 2026-10-07

### Agregado

- Kit reutilizable con iniciadores Windows/PowerShell y shell, instalación local de los
  MCP KiCad, CRG y Graphify, entornos separados y dependencias fijadas con hashes.
- Configuración de Codex, Claude Code y Gemini CLI, cinco skills, roles y hooks de continuidad.
- Entrevista inicial en lenguaje sencillo y reglas de ingeniería, aplicabilidad IPC,
  revisión, packaging y preparación para fabricación.
- Plantillas por producto para requisitos, decisiones, planes, roadmap, sesiones,
  cumplimiento, verificación y fabricante.
- Grafos locales con procedencia, extracción de conectividad KiCad y consultas acotadas.
- Comprobaciones ERC/DRC/paridad, exportación a candidato de fabricación y ZIP/manifiesto.
- Exportación de un kit limpio, preservación/restauración de configuración ajena y CI
  declarativa para Windows/Linux.

Validación: 12 pruebas aprobadas, instalación y protocolo MCP comprobados en Windows,
con pruebas reales de KiCad en una copia aislada. [Evidencia y límites](docs/development/2026-10-07-closeout.md).

Las validaciones del kit no equivalen a certificación IPC, ensayo eléctrico de un producto
ni conexión autenticada de todos los clientes.
