# Cierre de mantenimiento: onboarding 1.3.1

Fecha: 2026-10-11. Pedido: implementar los puntos 1 a 5 de la revisión del onboarding;
la evaluación con una persona principiante se realizará después.

## Resultado

- README ordenado por dependencias: elegir aplicación, instalar e iniciar sesión,
  preparar carpeta, configurar, abrir el chat y describir la idea. Cada paso explica
  acción, resultado esperado y continuación; detalles avanzados quedan después.
- Ayuda inicial para aplicaciones ausentes, menú vacío, errores, confianza y reanudación.
- Selector con nombres legibles, rutas en salida detallada y apertura voluntaria de la
  sección de instalación del HTML. Entrada redirigida y CI no abren ni preguntan por ayuda.
- Mensajes de preparación con siguientes acciones y distinción entre archivos locales
  preparados, comprobaciones de herramientas y acceso a cuentas de IA.
- Bienvenida: «Te voy a acompañar paso a paso. Podés responder “no sé”. Primero contame
  qué te gustaría construir y qué debería hacer». Se adapta si ya describió la idea;
  al retomar se resume estado y siguiente paso. Se omitió la frase indicada por el usuario.
- Versión 1.3.1, HTML regenerado y ZIP con manifiesto; historial anterior conservado.

## Evidencia

- `python -m unittest discover -s tests -v`: 29 pruebas aprobadas, sin omisiones.
  Incluye selector de Windows, error de aplicación, opciones inválidas, salida manual,
  ausencia de aplicaciones con entrada redirigida y apertura de ayuda elegida por el usuario.
- Apertura del navegador simulada en tests: selección 1 abre la URI local y la sección
  correcta; 0/Enter no abren; ausencia del HTML o fallo del navegador tienen salida recuperable.
- Copia real bajo `.kit-cache/onboarding-1.3.1`: ejecutar `iniciar.ps1` con raíz explícita
  y `-DryRun`, después `-SkipInstall -NoAgent`. Configuración y skills generadas para 1.3.1.
  Nuevo dry-run sobre requisitos modificados conserva todos los hashes de archivos.
  No se inicializó Git en esa copia.
- HTML generado con Markdown 3.8.2 disponible en `.kit-cache/render-deps`.
  Hash de README, navegación interna y destinos de enlaces locales verificados por tests.
- ZIP comprobado con test de integridad, hashes de cada archivo y hash del paquete
  contra el manifiesto. Paquetes previos conservados.

## Límites y siguiente paso

No se reinstalaron programas del sistema ni dependencias remotas en la comprobación
manual; se validó el iniciador con dry-run y configuración sin instalación. Las pruebas
del selector usan aplicaciones simuladas y no comprueban autenticación, conexiones de
sesiones reales ni comportamiento conversacional de modelos. La bienvenida queda exigida
por las instrucciones, no demostrada mediante una sesión autenticada.

Pendiente del usuario: recorrer el inicio con una persona principiante y registrar dónde
necesita ayuda, incluyendo primera conversación y reanudación al día siguiente.
No se crearon commits, no se publicó el kit ni se modificaron proyectos externos.
