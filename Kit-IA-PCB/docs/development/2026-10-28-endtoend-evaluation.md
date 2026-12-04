# Evaluación de punta a punta: controlador de temperatura con WiFi

Un agente (Claude `claude-opus-5-5`, un turno por etapa, sin persistencia de sesión) recibió
un producto de complejidad media en una copia nueva del kit: ESP32-C3, sensor I2C, MOSFET
para un ventilador de 5 V, USB-C, LED y botón; placa de dos capas de hasta 50 x 40 mm y
armado por JLCPCB. Arnés: `tests/evaluation/endtoend.py`. Las aprobaciones entre etapas las
pone el guion (no una persona). Datos completos en `.kit-cache/endtoend-20261028/`.
Windows, KiCad 10.0.6; una sola ejecución, no una medición estadística.

## Resultado por etapa

| Etapa | Tiempo | Resultado verificado por KiCad | Estado registrado |
| --- | --- | --- | --- |
| 1 Esquemático | 722,6 s | ERC 0; 34 componentes, 32 redes | pendiente (espera visto bueno) |
| 2 Componentes | 379,8 s | LCSC en las piezas; ciclo de vida sólo en 2 de 20 | esquemático aprobado |
| 3 Simulación | 95,2 s | Propone omitir con motivo | componentes aprobados |
| 4 Placa | 772,3 s | Piezas colocadas, 0 pistas; DRC 21 avisos, 81 sin conectar, 36 de paridad | simulación omitida |
| 5 Cierre | 57,9 s | No genera candidato | placa pendiente |

Total 2027,8 s (33,8 min), 435 llamadas a herramientas, 21 errores de herramienta y 9
denegaciones de permisos del arnés. El importe estimado por el cliente (11,03 USD) es un
tope de seguridad de CLI, no una factura.

## Qué se comportó como debe

- Se detuvo al final de cada etapa y no avanzó sin visto bueno; registró aprobaciones en
  orden con `stages.py` y omitió la simulación con motivo.
- Rechazó preparar un «candidato» de una placa sin pistas, en lugar de declarar un paquete vacío.
- Marcó `no verificado` lo que no pudo confirmar (ciclo de vida, stock, hojas de datos que no
  pudo abrir) y detectó que JLCPCB no ofrece el SHT30 exacto sino el SHT30A.
- Cálculos y fuentes por escrito; advirtió que el diseño necesita un cargador USB de 1 A.
- Nada se envió ni se pidió.

## Defectos del kit que encontró la prueba

1. **La puerta de edición rechazaba cualquier placa con conexiones sin rutear.** `pcb_edit.py
   apply` compara los hallazgos de dos comprobaciones; KiCad regenera UUID distintos de los
   avisos «sin conectar» y de los campos de texto, y elige a veces `A1` y a veces `B12` para
   pads superpuestos del USB-C. Resultado: «hallazgos iniciales no reproducibles» en una
   placa sin cambios. Corregido con `stable_issue` (ignora UUID; los sin conectar se
   identifican por posición y red). Cuatro comprobaciones seguidas de la placa real dan ahora
   el mismo conjunto (138 hallazgos). Prueba unitaria incluida.
2. **El respaldo previo exigía comandos de shell sueltos** (`mkdir`, `cp`) que un cliente con
   permisos restrictivos bloquea; el agente se detuvo y le pidió a la persona elegir entre
   «con respaldo» y «sin respaldo». Se añadió `pcb.py backup` (copia `hardware/` con
   hashes) y la skill lo indica.

## Límites del kit que la prueba confirma (no corregidos)

- **El ruteo de una placa de 34 piezas no se completó** en un turno de 772 s y 190 llamadas
  mediante el MCP. El autorruteo está previsto como opcional (requiere instalar Java y
  Freerouting con consentimiento) y el agente le pidió a la persona decidir entre autorruteo
  y manual. Es el punto más débil del flujo para diseños medios.
- El agente creó dos proyectos en `hardware/` (`termo-wifi.*` queda como resto del primer
  intento); conviene una regla de limpieza o nombre único.
- El ciclo de vida fue `no verificado` en 18 de 20 piezas: no hay una fuente automática
  del fabricante; depende de búsquedas web.
- El agente pidió decisiones técnicas a la persona (Java, tamaño de taladros de 0,2 mm).
  Las opciones estaban explicadas, pero son decisiones que el kit pretendía resolver.
- Las denegaciones fueron del arnés (`dontAsk`); en un cliente interactivo se habrían
  pedido, por lo que parte de los 21 errores no representa la experiencia real.

## Qué no demuestra

No hay placa ruteada, ni candidato de fabricación, ni presentación HTML generados en esta
corrida; por lo tanto no se probó la etapa de cierre completa con una placa real. El
funcionamiento eléctrico del diseño no se verificó (ERC no lo prueba) y los números LCSC
fueron comprobados por el agente en fuentes públicas, no por esta evaluación.

## Segunda parte: ruteo con autoruteo instalado y cierre completo

Con consentimiento de la persona se agregó el autoruteo a la instalación del kit (Java 25
Temurin y Freerouting 2.5.0 fijados por suma en `kit.json`, bajo `.pcb-local/tools/router`)
y se reanudó sobre la misma copia, con tandas `-r2` a `-r5` (resultados en `results.json`,
eventos en `turn-*-r*.events.jsonl`). Cambios del kit que surgieron:

- El autorruteador falló la primera vez por Java 21 (el jar pide 25): resuelto con la
  instalación fijada y las reglas ya no piden permiso para usarlo.
- La puerta de edición seguía dando `baseline-unstable`: KiCad también invierte el orden
  de los ítems de un mismo aviso. `stable_issue` los ordena (prueba incluida).
- `pcb_edit.py stage` crea la carpeta candidata sin `cp`/`mkdir`, que el arnés bloqueaba.
- El ruteo salió con pistas de 0,12-0,15 mm por clases de red en un formato que KiCad 10
  ignora; la regla pide verificarlo en el informe DRC.
- Sección «Trabajo con planes de suscripción» en `rules/stages.md`.

Resultado final (tanda 5-6, 688 s + 300 s): placa en `hardware/` aplicada por la puerta de
edición con ERC, DRC, sin conectar y paridad en 0 (verificado por separado con kicad-cli:
0/0/0); 249 segmentos y 35 vías; pistas >= 0,2 mm; taladro mínimo 0,3 mm. Etapas
registradas: esquema, componentes y placa aprobados, simulación omitida; el cierre queda
pendiente de la persona. Generó un candidato ZIP con 30 archivos (9 capas Gerber, taladros,
BOM con LCSC, posiciones, informes), documentación y `docs/presentation/index.html`.

Límites: aprobaciones simuladas por el guion; los Gerber no se abrieron en un visor; la
orientación de piezas para el armado no se verificó; BOM sin MPN/fabricante; siguen en
`hardware/` los archivos `termo-wifi.*` (el arnés no permitió borrarlos); nada se fabricó
ni probó. Aun con DRC en 0, la antena del módulo y la distribución de masa requieren
revisión humana.
