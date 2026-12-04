# Cierre de limpieza de atribución Git — 2026-10-11

Pedido: quitar atribuciones de IA de los mensajes de commit y evitar que se agreguen.
El historial original tiene tres commits locales, sin remoto; el primero figura en
el reflog el 2026-10-10 a las 13:46:39 -0300. El reflog no identifica la aplicación
que ejecutó Git.

Se retiran las líneas de coautoría de los tres mensajes, conservando árboles,
identidades, fechas y secuencia de padres. Los identificadores cambian. El índice
y los archivos de trabajo previos se preservan. Respaldo local en `.kit-cache`.
Se desactiva atribución de commits, PR y enlaces a sesiones en `.claude/settings.json`;
AGENTS.md establece la preferencia y exige pedido para crear commits/inicializar Git.
No se crea un commit adicional ni se publica nada.

Validación: comparación de metadatos y árboles de cada commit, ausencia de atribución
en el historial visible y comprobación del índice y archivos de trabajo.
El preflight de producto no aplica: falla porque esta raíz es el kit reutilizable,
sin `.pcb-kit/project.json`; se consultaron las fuentes y Git directamente.
