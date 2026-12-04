# Kit IA para diseñar productos con KiCad

Convertí una idea en un proyecto de electrónica acompañado por **Codex de OpenAI o
Claude Code de Anthropic**. El kit les da instrucciones para preguntar, guardar los
avances, trabajar con KiCad y revisar los archivos antes de preparar la fabricación.
Podés empezar sin saber programar ni usar IA. Las decisiones técnicas se explican;
podés responder **«no sé»**.

Versión del kit: **1.8.1**.

## Tu primera vez: empezá acá

**Objetivo de este recorrido:** abrir el chat de tu producto, dejar el entorno
comprobado y contar tu idea. El primer resultado es un plan y preguntas claras.
El diseño y su revisión vienen después, por etapas.

Necesitás una computadora, Internet para las descargas y una cuenta habilitada para
la aplicación que elijas. El kit es gratuito; las cuentas, planes y límites los
define cada proveedor. Consultalos en su guía oficial antes de contratar.
La guía visual principal usa Windows. Para macOS/Linux, consultá
[otras plataformas](#inicio-avanzado-y-otras-plataformas).

### 1. Elegí dónde conversar

Si venís de usar el chat del teléfono o del navegador, **empezá con VS Code y una
extensión**: vas a tener la conversación y los archivos juntos en una ventana.
VS Code es el programa donde abrís la carpeta; la extensión agrega el asistente.
Elegí **una** de estas dos IA para tu primera sesión:

| Quiero usar | Con botones: VS Code | Con comandos: consola |
| --- | --- | --- |
| OpenAI | **Codex**, publicado por **OpenAI** | **Codex CLI**: comando `codex` |
| Anthropic | **Claude Code**, publicado por **Anthropic** | **Claude Code**: comando `claude` |

Una **consola** o **terminal** es una ventana donde pegás comandos y presionás Enter.
Un **agente** es la aplicación de IA que puede leer y cambiar los archivos del
proyecto y ejecutar herramientas con los permisos que le das.

¿Querés usar sólo la web? Leé [el recorrido web](#usar-la-web-de-openai-o-claude):
necesita un entorno con archivos y herramientas; escribir un prompt en un chat común
no conecta automáticamente la carpeta ni KiCad de tu PC.
Si preferís una ventana de escritorio sin editor, seguí
[el recorrido para apps de escritorio](#usar-una-aplicacion-de-escritorio-sin-vs-code).

### 2. Instalá VS Code y tu extensión

**Instalación asistida en Windows:** si todavía no tenés VS Code, podés preparar
primero la carpeta del paso 3 y ejecutar **INICIAR.cmd**. Te ofrecerá Codex, Claude
Code, ambas extensiones o continuar sin editor. Detecta lo que falta, muestra la
lista (incluido Git si falta) y **sólo instala esa lista si contestás «s»**. Enter la
omite. Después abrí VS Code e iniciá sesión vos. Si preferís instalar manualmente:

1. Descargá [Visual Studio Code](https://code.visualstudio.com/) e instalalo.
2. Abrilo. Presioná **Ctrl+Shift+X** para abrir **Extensiones**.
3. Buscá e instalá **Codex** de OpenAI o **Claude Code** de Anthropic.
   Comprobá el editor usando el enlace oficial de abajo.
4. Abrí el icono del asistente e iniciá sesión con tu cuenta. Si tu cuenta no tiene
   acceso, seguí la ayuda de ese proveedor; el kit no crea cuentas ni habilita planes.

| IA | Extensión oficial y ayuda para abrirla |
| --- | --- |
| OpenAI | [Instalar y abrir Codex](https://developers.openai.com/codex/ide/). Si falta el icono, abrí Ctrl+Shift+P y buscá **Codex: Open Codex Sidebar**. |
| Anthropic | [Instalar y abrir Claude Code](https://code.claude.com/docs/en/vs-code). Abrí su icono; si no aparece, buscá **Claude Code** en Ctrl+Shift+P. |

Las capturas siguientes muestran las fichas reales de ambas extensiones en VS Code.
Los colores, botones y textos pueden variar con la versión o el idioma.

![Ficha real de Codex de OpenAI en VS Code](Kit-IA-PCB/docs/assets/primer-proyecto/02-codex-extension.png)

![Ficha real de Claude Code de Anthropic en VS Code](Kit-IA-PCB/docs/assets/primer-proyecto/03-claude-extension.png)

Si preferís consola, podés saltear VS Code y seguir
[Instalar tu agente](#instalar-tu-agente). Después volvé al paso 3.

<a name="3-prepara-una-carpeta-para-tu-producto"></a>

### 3. Prepará una carpeta para tu producto

1. En el Explorador de Windows creá una carpeta llamada **Mi-Destellador**.
2. [Descargá el ZIP del kit](https://github.com/gabriels1289/Kit-IA-PCB-Descargas/releases/download/v1.8.1/Kit-IA-PCB-1.8.1.zip) y elegí **Extraer todo**.
   Copiá la carpeta extraída **Kit-IA-PCB** dentro de **Mi-Destellador**.
3. Abrí **Mi-Destellador → Kit-IA-PCB**. Tenés que ver **INICIAR.cmd** y **README.html**.
   Si quedaron dos carpetas Kit-IA-PCB anidadas, conservá un solo nivel.
4. En VS Code elegí **Archivo → Abrir carpeta** y seleccioná **Mi-Destellador**.

```text
Mi-Destellador/                 ← Abrí ESTA carpeta con tu IA
└── Kit-IA-PCB/
    ├── INICIAR.cmd             ← Doble clic para preparar
    └── README.html             ← Esta guía, también sin Internet
```

La captura muestra una copia de demostración abierta en VS Code. La carpeta
**Mi-Destellador** es el producto; **Kit-IA-PCB** contiene las herramientas reutilizables.
Cada producto nuevo lleva su propia copia limpia del kit.

![Carpeta real de demostración Mi-Destellador abierta en VS Code](Kit-IA-PCB/docs/assets/primer-proyecto/01-vscode-carpeta.png)

¿Ya tenés un circuito KiCad? Pedí **«Quiero revisar un diseño existente; inspeccionalo
y trabajá sobre una copia conservando los originales»**. Seguí
[Proyecto KiCad ya iniciado](Kit-IA-PCB/docs/existing-project.md) antes de modificarlo.

### 4. Prepará las herramientas del producto

Desde el Explorador, hacé doble clic en **Kit-IA-PCB → INICIAR.cmd**. La ventana
primero ofrece el editor y Git opcionales; luego prepara la configuración local e instala las herramientas de diseño faltantes,
incluido KiCad. Necesita Internet y puede tardar varios minutos. Revisá los avisos
de Windows y las aplicaciones que instala. También crea historial Git local si
falta y está disponible; si rechazaste instalar Git y no lo tenés, continúa sin
historial. Eso no sube el producto a Internet.

**Cómo reconocer el resultado:** debe indicar **«Proyecto preparado»** y completar
las comprobaciones de herramientas. Un error significa que falta resolver ese paso;
copiá su texto para pedir ayuda. Una preparación con `SkipInstall` sólo crea archivos:
no demuestra que las herramientas estén instaladas.

Al final, el menú puede ofrecer **Codex** o **Claude Code** si sus comandos están
instalados. Para seguir en VS Code, elegí **0** o Enter. **Reiniciá VS Code** y abrí
otra vez **Mi-Destellador** para que el asistente lea la configuración nueva.
Las extensiones no necesitan aparecer en ese menú.

Si querés que tu agente local haga la preparación, abrí el chat desde
**Mi-Destellador** y pegá:

```text
Instala y configura este kit siguiendo Kit-IA-PCB/agent-install-prompt.md.
Usa la carpeta de este producto como raíz explícita. Primero muestra el diagnóstico
y el plan; si ya hay configuración, haz dry-run. Verifica las herramientas y dime
qué falta. Guíame con pasos simples: es mi primera vez usando un agente.
```

### 5. Escribí tu primer mensaje

En el **panel de Codex o Claude Code**, pegá lo siguiente. Si lo elegiste en el menú
de INICIAR, el mensaje de inicio ya fue enviado: contale tu idea cuando te pregunte.
El texto va en el chat del asistente, no en PowerShell ni en un archivo:

```text
Inicia el proyecto con el kit de esta carpeta. Es mi primera vez.
Quiero una luz que parpadee, alimentada con 5 V de una fuente USB.
No sé elegir componentes ni fabricante. Preguntame de a una decisión por vez,
explicame las opciones y guardá lo que acordemos para continuar otro día.
Antes de diseñar, comprobá qué herramientas podés usar realmente.
```

**Qué debería pasar:** el agente comprueba el entorno, da la bienvenida y hace
preguntas breves sobre tu idea. Podés contestar **«no sé, recomendame una opción»**.
Si pide confiar en la carpeta, comprobá que sea la de tu producto. Si pide habilitar
herramientas, pedile que explique el aviso si no lo entendés. Tener la extensión
instalada o ver los archivos de configuración no demuestra que el asistente pueda
usar KiCad: debe comprobarlo en esa sesión.

### 6. Trabajá en pasos pequeños y mirá los resultados

| Vos podés escribir | Qué deberías recibir |
| --- | --- |
| «Antes de dibujar, resumí lo que acordamos y lo que falta decidir». | Requisitos comprensibles y pendientes. |
| «Mostrame el esquema y explicame cada bloque». | Esquema visible y explicación, con sus comprobaciones. |
| «¿Qué cambió y qué comprobaste? Mostrame las imágenes». | Cambios, evidencia y límites; podés pedir correcciones. |
| «¿Está actualizado el PCB con el esquema y la lista de piezas?» | Comparación de esa revisión y diferencias pendientes. |
| «Explicame este error sin términos técnicos y proponé cómo resolverlo». | Causa comprobada o incertidumbre, y siguiente acción. |

El agente presenta cada etapa para que la revises: **circuito → componentes →
simulación si aporta valor → placa → paquete de fabricación**. Si algo no se entiende,
pedí que lo explique. Aprobar una etapa requiere tu respuesta; cambiar después el
circuito puede requerir revisar de nuevo la placa y sus archivos.

**Aprendizaje de proyectos reales:** «sin errores» depende de las reglas que se
comprobaron. Además del chequeo automático, hay que mirar la placa, verificar piezas
y revisar el paquete de la misma versión. Un archivo candidato no demuestra que el
circuito se haya fabricado o probado. El kit prepara una entrega local para revisar;
las compras y los envíos se deciden aparte.

### 7. Cerrá y retomá sin empezar de nuevo

Antes de salir, escribí:

```text
Guardá el avance: qué hicimos, qué se comprobó, qué falta y cuál es el próximo paso.
```

Otro día, abrí **la misma carpeta Mi-Destellador**, entrá al panel de Codex o Claude
Code y escribí **«Retomá el proyecto desde el último avance guardado»**. No hace falta
reinstalar. Podés cambiar de IA usando esa misma carpeta: los avances escritos en los
archivos permiten continuar, aunque la otra IA no vea el historial privado del chat.
Usá una sola sesión que cambie archivos a la vez.

<a name="usar-una-aplicacion-de-escritorio-sin-vs-code"></a>

## Usar una aplicación de escritorio sin VS Code

**VS Code es opcional.** También podés usar la consola o una aplicación de
escritorio con acceso a la carpeta y ejecución de herramientas.

| Aplicación | Pasos para usar este kit |
| --- | --- |
| OpenAI: aplicación de escritorio con Codex | Instalá desde la [guía oficial de la app](https://developers.openai.com/codex/app/), iniciá sesión, abrí la carpeta **Mi-Destellador** y elegí Codex para el trabajo sobre archivos. Según la versión, la app puede aparecer como ChatGPT y ofrecer Chat/Work/Codex. |
| Anthropic: Claude Desktop, pestaña Code | Instalá desde la [guía oficial de escritorio](https://code.claude.com/docs/en/desktop), iniciá sesión, abrí **Code**, elegí el entorno **local** y seleccioná **Mi-Destellador** como carpeta. |

En ambos casos, ejecutá INICIAR desde el Explorador, elegí continuar por tu cuenta
y abrí una sesión nueva sobre esa carpeta. Pegá el mensaje del paso 5. Pedí al agente
que confirme la raíz, lea las instrucciones y pruebe sus herramientas. Si la app usa
otra copia del proyecto, por ejemplo una carpeta de trabajo Git, regenerá allí la
configuración con esa raíz explícita: las rutas de tu instalación anterior pueden
no servir. Si Code usa WSL, las herramientas de Windows no quedan instaladas en Linux.

Estos pasos se basan en la documentación oficial consultada el **2026-12-04**.
La instalación y las conexiones del kit dentro de esas apps de escritorio quedan
pendientes de validar en cada cuenta/versión. Si tu interfaz no puede abrir una
carpeta ni ejecutar herramientas, seguí el recorrido CLI o extensión.

<a name="usar-la-web-de-openai-o-claude"></a>

## Usar la web de OpenAI o Claude

**Sí es posible trabajar con agentes web si disponen de un entorno de ejecución.**
Para tu primera PCB recomendamos el recorrido local anterior, donde están KiCad,
los archivos y las herramientas del kit.

| Interfaz | Cómo empezar | Qué comprobar antes de diseñar |
| --- | --- | --- |
| Codex de OpenAI en la web | Seleccioná un proyecto/entorno con una copia de tu producto y del kit. Seguí la [guía oficial de entornos](https://developers.openai.com/codex/cloud/environments/). | El entorno remoto necesita KiCad CLI, Python, uv y las herramientas locales. La configuración de tu PC no configura ese entorno. |
| Claude Code de Anthropic en la web | Abrí Claude Code en la web y elegí un entorno con los archivos del producto según su [guía oficial](https://code.claude.com/docs/en/claude-code-on-the-web). | Comprobá si la sesión usa un entorno remoto o una carpeta local conectada. La documentación describe opciones que dependen de cuenta y configuración. |
| Chat habitual de ChatGPT o Claude, sin herramientas sobre tu carpeta | Usalo para entender conceptos o preparar una descripción de tu idea. | Adjuntar un ZIP o escribir una ruta no instala ni configura el kit en tu computadora. |

Para cualquiera de los dos agentes web, empezá con este mensaje:

```text
Quiero usar Kit-IA-PCB. Antes de cambiar archivos, decime en qué entorno estás,
qué carpeta del producto podés leer y escribir y si tenés Python 3.11+, uv y
kicad-cli. Leé las instrucciones del kit. Mostrame el diagnóstico y el plan de
instalación. Si falta acceso a archivos o herramientas, explicame cómo continuar
en local con Codex o Claude Code, sin afirmar que ya está instalado.
```

Si el proveedor requiere un repositorio o transferir archivos al servicio, elegí qué
compartir antes de conectarlo. **Este kit no tiene validado un recorrido completo de
diseño PCB en esas sesiones web.** Las instrucciones web se contrastaron con fuentes
oficiales el 2026-12-04; no son una prueba de conexión desde una cuenta.

## Recorrido por consola: OpenAI y Claude

Si te gusta pegar comandos, seguí [Instalar tu agente](#instalar-tu-agente) para
instalar **Codex CLI** o **Claude Code**. Abrí PowerShell desde el menú Inicio.
Después de instalar, ejecutá `codex --version` o `claude --version` y abrí el comando
correspondiente una vez para iniciar sesión.

Prepará la carpeta del paso 3 y ejecutá INICIAR del paso 4. Para abrir la consola
en el lugar correcto, entrá a **Mi-Destellador** en el Explorador, escribí
**powershell** en su barra de direcciones y presioná Enter. Ejecutá uno:

```powershell
codex
```

```powershell
claude
```

En la conversación que se abre pegá el mensaje del paso 5. Para volver, repetí el
comando desde esa carpeta y pedí **«Retomá el proyecto»**.

### Instalar sólo el editor y las extensiones, con aceptación

Este paso opcional sirve aunque ya hayas preparado el producto. Desde PowerShell
en **Mi-Destellador**, mirá primero qué falta (no instala):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Kit-IA-PCB\scripts\setup-workspace.ps1 -Editor both -IncludeGit -DryRun
```

Si aceptás **esa lista**, ejecutá:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Kit-IA-PCB\scripts\setup-workspace.ps1 -Editor both -IncludeGit -AcceptInstall
```

Reemplazá `both` por `codex` o `claude` si querés sólo una extensión; `none`
omite VS Code. Git es opcional con `-IncludeGit`. Sin `-AcceptInstall`, este comando
no instala. No cambia cuentas, identidad Git, claves ni permisos de tu IA. Si falta
winget, seguí los instaladores oficiales de [VS Code](https://code.visualstudio.com/)
y [Git](https://git-scm.com/install/windows). La instalación de extensiones usa la
[CLI oficial de VS Code](https://code.visualstudio.com/docs/configure/command-line).

La captura siguiente es una ejecución real de **preparación de archivos sin instalar
dependencias**, desde la terminal integrada de VS Code (PowerShell). Sirve para
reconocer dónde van los comandos y la raíz del producto; **no representa una
instalación completa ni una conexión a Codex/Claude**.
Muestra cero archivos nuevos porque se repitió sobre una copia ya preparada.

![Ejecución real de preparación local desde PowerShell en VS Code](Kit-IA-PCB/docs/assets/primer-proyecto/04-terminal-preparacion.png)

Sin agente también podés diagnosticar e instalar desde la raíz del producto:

```text
python Kit-IA-PCB/scripts/install.py check --root .
python Kit-IA-PCB/scripts/install.py plan --root . --providers codex,claude
python Kit-IA-PCB/scripts/install.py apply --root . --providers codex,claude
python Kit-IA-PCB/scripts/install.py verify --root . --providers codex,claude
```

`check` y `plan` no escriben. `apply` necesita uv y prepara los entornos locales.
Podés usar sólo `codex` o sólo `claude` en `--providers`. `repair` permite reintentar
una preparación incompleta conservando configuraciones personales. Si falta uv o
KiCad, seguí el instalador de Windows o las fuentes oficiales indicadas por el
diagnóstico. La conexión en cada IA se verifica al abrirla.

La instalación prepara además Java y Freerouting en `.pcb-local/tools/router`
(aproximadamente 120 MB, con versiones y hashes fijados). Si esa descarga falla,
el ruteo queda manual hasta reintentar con `repair`.

**Para usar en una charla:** abrí esta misma [guía en HTML](Kit-IA-PCB/README.html), que incluye
las capturas y funciona sin conexión junto a su carpeta `docs/assets`. Podés imprimirla
como PDF desde el navegador. La [procedencia de las capturas](Kit-IA-PCB/docs/assets/primer-proyecto/README.md)
explica qué se ejecutó y qué quedó sin validar.

## Guardar versiones con Git

**Git** guarda puntos de recuperación en tu computadora. **GitHub** es un servicio
opcional para compartir o respaldar un repositorio en Internet. Un chat guardado y
el diario del kit sirven para continuar; un commit de Git conserva una versión de
los archivos. Ninguno sustituye un respaldo del equipo.

INICIAR ofrece instalar Git si falta y puede crear el historial local. Para mirar
los cambios desde PowerShell en la carpeta del producto:

```powershell
git status
git diff --stat
```

También podés pedirle a Codex o Claude:

```text
Mostrame los archivos cambiados y las comprobaciones de esta revisión.
Antes de guardar una versión, revisá que no incluya claves, cachés ni datos privados.
```

Cuando quieras guardarla, pedilo explícitamente: **«Creá un commit de esta revisión
con mi identidad Git»**. Si falta tu nombre o correo de Git, el agente te lo pregunta;
no inventa identidad ni cambia tu configuración global. Conserva la autoría humana,
sin firmas ni coautorías de IA. Si querés marcar un envío, pedí un **tag** (una etiqueta
de versión) para el commit y paquete exactos que revisaste.

Para respaldar en GitHub, elegí primero el repositorio y quién puede verlo; pedí la
publicación por separado. El iniciador no crea repositorios remotos ni sube archivos.
Nunca compartas contraseñas o claves en el prompt.

## Herramientas útiles de la charla

Además de KiCad y Freerouting, podés sumar herramientas **cuando el proyecto las
necesite**: ngspice para simular circuitos, OpenSCAD para gabinetes, PrusaSlicer para
preparar su impresión y Playwright para inspeccionar páginas en un navegador real.
Git/GitHub ayudan a conservar y revisar versiones. Consultá el
[catálogo con usos, instalación y límites](Kit-IA-PCB/docs/herramientas-opcionales.md).
Las herramientas opcionales no son requisitos para contar tu primera idea.

<a name="instalar-tu-agente"></a>

## Instalar tu agente

Un agente es la aplicación de IA que conversa con vos y trabaja sobre los archivos.
Una **CLI** funciona en una consola; una **extensión** agrega un panel a VS Code.
Podés tener varios instalados: elegís uno para cada sesión. No necesitás instalar todos.
El kit prepara sus instrucciones; cada proveedor define las cuentas, planes y límites.

### Usar una consola (sin VS Code)

En Windows, abrí **PowerShell** desde el menú Inicio. Para las instalaciones con npm,
instalá antes [Node.js LTS desde su sitio oficial](https://nodejs.org/en/download),
cerrá y abrí PowerShell y comprobá `node --version` y `npm.cmd --version`.
`npm` es el instalador que viene con Node.js; en Windows usamos `npm.cmd` para evitar
que una política de PowerShell bloquee su archivo `.ps1`.

Ejecutá sólo el comando del agente que elijas:

| Agente | Instalación en PowerShell (Windows) | Comprobar instalación | Guía oficial |
| --- | --- | --- | --- |
| Codex | `npm.cmd install -g @openai/codex` | `codex --version` | [Instalación y primer uso](https://developers.openai.com/codex/cli/) |
| Claude Code | `winget install --id Anthropic.ClaudeCode --exact` | `claude --version` | [Instalación y cuenta](https://code.claude.com/docs/en/quickstart) |
| Gemini CLI | `npm.cmd install -g @google/gemini-cli` | `gemini.cmd --version` | [Instalación y requisitos](https://geminicli.com/docs/get-started/installation/) |

Cerrá y abrí la consola después de instalar para que encuentre los comandos nuevos.
Si falta winget, seguí las alternativas de la guía oficial de Claude. Para macOS/Linux,
consultá esas mismas guías (npm se usa sin `.cmd`). Gemini requiere Node.js 20 o posterior.

La primera vez que abras el agente, seguí el inicio de sesión que muestre. Codex ofrece
inicio con ChatGPT; Claude pide una cuenta habilitada para Claude Code; Gemini ofrece
[inicio con Google y otras opciones](https://geminicli.com/docs/get-started/authentication/).
No escribas contraseñas ni claves en el prompt ni en los archivos del producto.

Para iniciar sesión antes de configurar el producto, ejecutá `codex`, `claude` o
`gemini.cmd` en PowerShell, según tu elección. Cerrá la sesión después del acceso.
Volvé al [paso 3: preparar la carpeta](#3-prepara-una-carpeta-para-tu-producto).

### Usar VS Code

1. Instalá [VS Code](https://code.visualstudio.com/).
2. Abrí **Extensiones** con Ctrl+Shift+X. Instalá la del proveedor elegido desde su
   guía oficial: [Codex de OpenAI](https://developers.openai.com/codex/ide/),
   [Claude Code de Anthropic](https://code.claude.com/docs/en/vs-code) o
   [GitHub Copilot de GitHub](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/set-up-copilot/install-copilot-extension).
   Verificá el editor de la extensión para evitar homónimos.
3. Abrí el panel de la extensión elegida e iniciá sesión.
   En Copilot usá el modo **Agente** para que pueda trabajar con archivos y herramientas.
4. Volvé al [paso 3: preparar la carpeta](#3-prepara-una-carpeta-para-tu-producto).
   Después de INICIAR, abrí la carpeta del producto en VS Code; reinicialo si ya estaba abierto.

Una extensión instalada no implica que su CLI esté instalada. Si querés Gemini CLI,
usá la consola o la terminal integrada de VS Code siguiendo la sección anterior.
Si tenés varias extensiones, enviá el mensaje en el panel de la que querés usar.

## Después de INICIAR: empezar o retomar

Si elegiste un agente en el menú, ya recibió el mensaje de inicio/reanudación.
Respondé sus preguntas; podés empezar con «Quiero un destellador con un 555».

Si elegiste continuar manualmente, no apareció ninguna CLI o querés volver otro día:

1. Abrí la carpeta del producto en el Explorador. Escribí `powershell` en su barra de
   direcciones y presioná Enter; la consola se abre allí.
2. Ejecutá **un solo comando**, según el agente que querés usar:

   | Agente | Comando en PowerShell desde el producto |
   | --- | --- |
   | Codex | `codex` |
   | Claude Code | `claude` |
   | Gemini CLI | `gemini.cmd` |

   En macOS/Linux usá `gemini` en lugar de `gemini.cmd`; los otros nombres son iguales.
3. En la conversación del agente escribí **«Inicia el proyecto»** si es nuevo o
   **«Retomá el proyecto»** si ya trabajaste en él. Completá los pasos de confianza en la
   carpeta y las herramientas que solicite.
4. Describí tu idea y respondé las preguntas de la entrevista. No necesitás conocer KiCad
   ni términos de IA para empezar.

Podés cambiar de agente después: cerrá la sesión, abrí el otro desde la misma carpeta
y pedile que retome. Los avances documentados pertenecen al producto; el historial privado
del chat puede pertenecer sólo al agente anterior. Trabajá con una sesión que escriba a la vez.
No hace falta repetir INICIAR para cambiar entre clientes ya configurados. Si usaste
`-Providers` para limitar clientes, repetilo con `-Providers all` (primero dry-run si hay
configuración existente).

## Si algo no sale como esperabas

| Lo que ves | Qué hacer ahora |
| --- | --- |
| Todavía no instalé una aplicación de IA | Seguí [Instalar tu agente](#instalar-tu-agente), iniciá sesión y volvé a INICIAR. |
| El menú no muestra ninguna aplicación | Si usás VS Code, abrí el panel de tu extensión. Si usás consola, cerrá la ventana de INICIAR y volvé a abrirla después de instalar la aplicación. |
| La aplicación está instalada pero no aparece | Abrí una consola nueva y comprobá el comando de tu aplicación en la tabla de instalación. Las extensiones de VS Code no aparecen en el menú. |
| La instalación terminó con un error | Conservá el mensaje. Consultá [la ayuda de instalación](Kit-IA-PCB/docs/troubleshooting.md#problemas-al-empezar); si pedís ayuda, compartí el error sin contraseñas ni claves. |
| Me pide iniciar sesión o confiar en la carpeta | Seguí el aviso de tu aplicación para la carpeta de tu producto. Si no entendés el aviso, copiá su texto y pedí que te lo expliquen antes de aceptarlo. |
| Quiero continuar otro día | Abrí la misma carpeta con tu aplicación y escribí «Retomá el proyecto». No hace falta repetir la instalación. |

## Ejemplo

    Diseña un destellador con un monoestable 555.

El agente aclara primero si querés un destello al pulsar o parpadeo continuo. Después
resuelve con vos alimentación, tiempos, salida, tamaño, soldadura y fabricante, con
preguntas simples y opciones recomendadas. Guarda respuestas y propuestas por separado.
Desde el inicio pregunta si ya sabés quién va a fabricar la placa, para trabajar con las
medidas y posibilidades reales de esa empresa. Al terminar el diseño deja documentado quiénes
más podrían fabricarla, y cuáles además la entregan armada.
No hace falta conocer nombres de normas, herramientas ni reglas internas.

<a name="inicio-avanzado-y-otras-plataformas"></a>

## Inicio avanzado y otras plataformas

Desde PowerShell en la carpeta del producto, también funciona un solo comando:

    powershell -NoProfile -ExecutionPolicy Bypass -File .\Kit-IA-PCB\iniciar.ps1 -InstallSystem -Git

El iniciador prepara herramientas de diseño y puede abrir una CLI ya instalada.
Instalá primero tu agente siguiendo «Instalar tu agente». La opción `-OfferEditor`
ofrece VS Code y extensiones con aceptación; las CLI se instalan aparte. No crea
cuentas ni contrata suscripciones. Detectar un comando no verifica tu cuenta ni
la conexión MCP; eso se comprueba en la sesión de la aplicación.
Si tu diseño KiCad ya estaba empezado (de KiCad 7 en adelante, sin convertirlo), seguí
[Proyecto KiCad ya iniciado](Kit-IA-PCB/docs/existing-project.md): `adopt.py inspect` lo audita sin
escribir y `adopt.py copy` lo copia a `hardware/` sin tocar los originales.
Con -DryRun ves qué archivos prepararía sin instalar/escribir. En proyectos existentes
usalo primero: preserva reglas/servidores ajenos y se detiene ante conflictos.
-SkipInstall crea sólo instrucciones y estructura. -Providers codex,claude configura
esos clientes; por defecto **-Providers all** prepara los adaptadores disponibles.
El menú sólo ofrece CLI instaladas y configuradas para este producto. Se busca en
**PATH** (las carpetas donde la consola encuentra comandos), no en las extensiones de VS Code.
Si una CLI instalada no aparece, abrí una consola nueva y probá su comando `--version`.
Con **-NoAgent** preparás el kit sin abrir el menú; usalo también desde un agente o script.
Dry-run, SkipInstall, CI y entrada redirigida omiten la selección automáticamente.
Copilot incluye VS Code y CLI; el alias -Providers github también selecciona Copilot.
En macOS/Linux con uv y KiCad instalados: sh Kit-IA-PCB/iniciar.sh --git desde el producto;
después abrí manualmente la CLI elegida según «Después de INICIAR» (el menú es para Windows).

Si preferís que el agente ejecute todo, usá esta primera frase:

    Inicia este proyecto usando la carpeta Kit-IA-PCB. Instala lo necesario, verifica
    la configuración y después preguntame qué producto quiero hacer.

Copiar una carpeta interna no obliga a todos los agentes a descubrir sus reglas desde
la raíz. Ese primer mensaje o el iniciador establece los archivos de entrada; las
siguientes sesiones ya pueden empezar con «retomá el proyecto».

Para distribuir una copia limpia, ejecutar python scripts/export_kit.py en el kit:
crea dist/Kit-IA-PCB-1.8.1.zip sin cachés, entornos ni .git anidado. Descomprimir ese ZIP
dentro de la carpeta del producto también sirve para el paso 3. La guía IPC ya está
resumida en rules; el PDF educativo original no se incluye salvo --include-sources.

## Qué incluye

| Parte | Resultado |
| --- | --- |
| Instalación local | MCP KiCad, CRG y Graphify separados, dependencias con hashes |
| Clientes | Codex, Claude, Gemini, Copilot, Cursor, OpenCode y adaptación Cascade |
| Diseño | Requisitos, datasheets/cálculos, esquema, PCB, ruteo y revisión, por etapas que validás vos |
| Componentes | Lista con huellas, número LCSC, ciclo de vida (obsolescencia) y reemplazos sugeridos |
| IPC | Clase 1/2/3 registrada contigo, ancho de pista por corriente (IPC-2221), límites con fuente contra las reglas de KiCad y la placa, y matriz de cumplimiento (`ipc.py check`). La placa no se aprueba con filas pendientes |
| Contexto | Grafos locales con hashes y conexiones exportadas desde KiCad |
| Continuidad | Plan, roadmap, decisiones, cierres e historial por producto |
| Fabricación | Proveedor, caja, ERC/DRC/paridad y candidato ZIP/manifiesto |
| GitHub | Fuentes portables, exclusiones de cachés/secretos y CI del kit |

La base IPC parte del PDF aportado (una guía de trabajo, sin tablas) y fuentes oficiales; los valores de tablas de la norma sólo se usan con el texto autorizado como fuente. Pasar ERC/DRC no equivale a certificar
todas las normas ni a probar físicamente el producto. Los MCP KiCad son comunitarios;
el agente comprueba sus capacidades y el ruteo disponible antes de usarlos.

## Clientes y sus diferencias

| Cliente | Qué configura el iniciador |
| --- | --- |
| Codex | MCP, skills, roles y hooks de prompt y subagente |
| Claude Code | MCP, skills, roles y hooks de prompt y subagente |
| Gemini CLI | MCP, skills, roles y BeforeAgent |
| GitHub Copilot en VS Code | MCP del workspace, skills, agentes, instrucciones y hooks compartidos |
| GitHub Copilot CLI | MCP del proyecto, skills, agentes y hooks compatibles con GitHub |
| Cursor | MCP, reglas permanentes, skills, agentes y beforeSubmitPrompt/subagentStart |
| OpenCode | MCP local, skills, subagentes y plugin para la API compatible |
| Windsurf/Cascade | Reglas, skills y hook de prompt; MCP preparado para importar a nivel de usuario |

Para Cascade, fusionar los servidores de .pcb-kit/adapters/windsurf-mcp.json desde su
panel MCP con los propios. Utiliza configuración de usuario; copiar un mcp_config.json
al proyecto no lo conecta automáticamente. El perfil limita herramientas para Cascade.
Devin Local utiliza otra configuración: consultar [compatibilidad](Kit-IA-PCB/docs/clients.md).
Se genera .pcb-kit/adapters/portable-mcp.json para otros clientes MCP, como Cline o
Roo Code, que pueden seguir las instrucciones comunes de AGENTS.md.

GitHub.com es un servicio; su agente de programación pertenece a GitHub Copilot.
El kit incluye sus instrucciones/agentes, pero un trabajo en la nube necesita preparar
su entorno y MCP: no accede a los ejecutables KiCad de tu PC. La entrevista de un
producto nuevo se resuelve en una sesión interactiva antes de enviarlo a ese agente.

## Preflight de cada prompt

**Antes de analizar cada pedido se comprueban y refrescan CRG y Graphify**, igual que
en los kits de ejemplo. El hook espera a que termine; no lanza un refresco en segundo
plano mientras el agente ya está trabajando.

Reutiliza índices vigentes y reconstruye los que cambiaron, según fuentes, configuración,
versiones y Git. Los prompts no se guardan en los grafos. Cada subagente verifica el mismo
preflight antes de empezar. El resultado queda en .pcb-local/preflight.json.
CRG se publica mediante una transacción SQLite compatible con lectores abiertos;
Graphify recarga el JSON actualizado.

Si falla o la aplicación no ejecuta hooks, las instrucciones obligan al agente a ejecutar
el comando y revisar el resultado primero. Si no puede actualizar, usa fuentes directas,
sin consultar grafos viejos. La activación y confianza de hooks pertenece al cliente.

    python Kit-IA-PCB/scripts/preflight.py --root .

## Verificar la instalación

Desde la raíz del producto:

    python Kit-IA-PCB/scripts/bootstrap.py doctor
    python Kit-IA-PCB/scripts/preflight.py --root .
    .pcb-local/venvs/kicad/Scripts/python.exe Kit-IA-PCB/scripts/smoke.py

doctor distingue instalación y conexión. smoke comprueba el protocolo y discovery de
los servidores sin editar un diseño; el panel MCP de cada cliente confirma su sesión real.
En Codex abrí **/hooks** para revisar/confiar los hooks nuevos: esa confirmación pertenece
al cliente. Claude puede pedir aprobación de MCP de proyecto; Gemini puede pedir confianza
en la carpeta. Reiniciá después de instalar/mover/configurar.
Si la interfaz no admite hooks/skills nativos, las entradas conservan las instrucciones.
Verificá también el panel de la aplicación elegida: los archivos preparados no demuestran
que una cuenta, modelo o sesión ya esté conectado.

El agente avanza por etapas y espera tu visto bueno en cada una: esquemático, lista de
componentes, simulación (si es posible), placa, y por último caja, archivos de fabricación,
documentación y una presentación HTML. El estado se ve con:

    python Kit-IA-PCB/scripts/stages.py status

El agente registra tu aprobación con `stages.py approve` sólo después de que se la des.
KiCad es la herramienta de diseño; el catálogo LCSC se usa desde el campo LCSC de cada pieza.

Para un diseño creado después de la entrevista:

    python Kit-IA-PCB/scripts/pcb.py check --schematic hardware/placa/placa.kicad_sch --board hardware/placa/placa.kicad_pcb
    python Kit-IA-PCB/scripts/pcb.py net-graph --schematic hardware/placa/placa.kicad_sch
    python Kit-IA-PCB/scripts/pcb.py query --component U1

Para preparar fabricación: completar el fabricante elegido en
docs/manufacturing/supplier.json y pedir al agente que prepare/revise el paquete.
Las alternativas de fabricación y montaje quedan en docs/manufacturing/ALTERNATIVES.md.

Con el candidato revisado, el agente prepara el correo para la empresa elegida:

    python Kit-IA-PCB/scripts/pcb.py mail-draft --candidate releases/<candidato>
    python Kit-IA-PCB/scripts/pcb.py mail-check --mail releases/<candidato>-mail-<fecha>

Genera un ZIP sólo con lo que la empresa necesita y el cuerpo del correo en español, en
inglés y en el idioma de la empresa (esa traducción la hace el agente y conviene revisarla).
Es un pedido de cotización: no envía nada, vos lo mandás desde tu correo.
Cuando la empresa responde y aceptás su cotización, el mismo comando con --purpose order
redacta la orden de compra para esos mismos archivos; antes te pide confirmar empresa,
cantidad y total. Los borradores no se suben a Git porque llevan tu nombre y dirección.
release deja estado de candidato, exige ERC/DRC/paridad sin violaciones y exporta archivos;
la BOM, posiciones, documentos y revisión visual aún se adaptan/verifican antes del pedido.

## Tus avances

Todo vive en la carpeta del producto:

    Mi-Destellador/
      Kit-IA-PCB/           Kit reutilizable
      .pcb-kit/            Perfil y modelos
      .agents/, .claude/, .gemini/, .codex/   Integraciones locales
      .github/, .vscode/, .cursor/, .opencode/, .windsurf/   Clientes adicionales
      hardware/            Fuentes KiCad
      firmware/            Cuando corresponda
      docs/project/        Requisitos
      docs/decisions/      Decisiones y propuestas
      docs/planning/       Plan, roadmap y handoff actual
      docs/sessions/       Historial de cierres
      docs/compliance/     Matriz de requisitos aplicables
      docs/verification/   Pruebas y reportes
      docs/manufacturing/  Proveedor, alternativas, caja y revisión
      releases/            Candidatos y entregas
      .pcb-local/          Entornos, backups y logs excluidos de Git

Para otro producto: otra carpeta, kit limpio y el mismo iniciador.
Para mover/clonar: conservar docs/fuentes y repetir iniciador allí para recrear rutas y
entornos. Git no respalda automáticamente en GitHub: elegí repositorio, preferentemente
privado, e indicá al agente si querés configurarlo/subirlo. El iniciador no publica ni
envía el diseño a terceros.

## Mantenimiento

El kit incorpora [UAMES](Kit-IA-PCB/docs/uames.md): memoria local de experiencias con evidencia,
recuperación por tarea, revisión de vigencia y propuestas de mejora. Complementa el
historial del producto; los agentes consultan y capturan conocimiento según la entrada
común. La memoria privada queda en `.uames`, fuera de Git, grafos y paquetes. No se
sincroniza ni convierte aprendizajes en permisos. [Informe y límites](Kit-IA-PCB/docs/development/2026-10-16-uames-closeout.md).

- Modelos por rol: .pcb-kit/models.json y repetir inicio para regenerar agentes.
  [Política de orquestación](Kit-IA-PCB/rules/orchestration.md).
- [Arquitectura/compatibilidad](Kit-IA-PCB/docs/architecture.md).
- [Detalle por cliente](Kit-IA-PCB/docs/clients.md).
- [Historial de versiones y cambios](Kit-IA-PCB/CHANGELOG.md).
- [Edición HTML de esta guía](Kit-IA-PCB/README.html), para abrir sin conexión.
- [Fuentes/versiones](Kit-IA-PCB/docs/sources.md).
- [Solución de problemas](Kit-IA-PCB/docs/troubleshooting.md).
- Tests: python -m unittest discover -s tests -v.
- Regenerar HTML: uv run --with Markdown==3.8.2 python scripts/render_readme.py.
- bootstrap.py restore muestra el plan; --execute restaura sólo archivos no cambiados.
  Si el producto avanzó, se detiene para conservarlo; usar backups selectivos.
