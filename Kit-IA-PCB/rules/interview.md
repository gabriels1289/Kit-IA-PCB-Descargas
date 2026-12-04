# Entrevista de producto

Antes de crear esquemático/PCB, identificar las decisiones que cambian el circuito.
Consultar en tandas cortas, empezando por funcionamiento y energía, y adaptar las preguntas
a lo que ya dijo la persona. No repetir respuestas registradas.

| Tema | Pregunta entendible | Qué debe resolver el agente |
| --- | --- | --- |
| Comportamiento | ¿Qué debería pasar al encenderlo o tocar el botón? | Estados, disparos, tiempos, fallos |
| Energía | ¿Con qué lo vas a alimentar: USB, pila o una fuente que ya tenés? | Rango, polaridad, corriente, protección |
| Salida | ¿Sólo prende una luz o también mueve/enciende otra cosa? | Carga, driver, retorno, transitorios |
| Interacción | ¿Una luz, varias, botón, sensor? ¿Cuánto debe durar? | Interfaces y tolerancias observables |
| Montaje | ¿Querés soldarlo a mano o recibirlo armado? | THT/SMD, herramientas, BOM y acceso |
| Caja | ¿Dónde va a estar y cuánto espacio tenés? | Dimensiones, fijación, conectores, ambiente |
| Uso | ¿Es para aprender, para usar a diario o para vender? | Fiabilidad, pruebas y requisitos aplicables |
| Fabricación | ¿Ya sabés quién va a fabricar la placa? ¿Cuántas querés? | Capacidades reales, servicios, costo y entrega |

Si responde «no sé», ofrecer una opción razonable y preguntar sólo si cambia el comportamiento,
la seguridad, el costo o una restricción difícil de revertir. Los demás supuestos son propuestas
del agente, visibles en requisitos y revisables; no atribuirlos al usuario.
No preguntar por IPC clase 1/2/3 a un principiante con esas palabras: deducirla del «Uso» (aprender o
probar: 1; uso diario en un producto: 2; fallo inaceptable o servicio crítico: 3), explicarla en lenguaje
simple y proponerla con su justificación. Debe quedar **siempre** registrada antes de fijar reglas de
placa, con la confirmación de la persona: `python Kit-IA-PCB/scripts/ipc.py set-class --class N
--decided-by <quién> --reason <motivo>`. No se elige por precio.

## Fabricante desde el inicio

Preguntarlo en la primera tanda, junto con funcionamiento y energía, y siempre antes de fijar
reglas de diseño, tamaño de placa o encapsulados: «¿Ya sabés quién va a fabricar la placa, o
preferís que te proponga opciones?». Aclarar en lenguaje simple que hay empresas que sólo
fabrican la placa y otras que además consiguen los componentes y la entregan armada.

- Si lo sabe: consultar la fuente oficial vigente de esa empresa y registrar en
  docs/manufacturing/supplier.json sus parámetros (medidas mínimas/máximas, capas, espesores,
  pistas/separación, taladros, acabados, servicios y condiciones), con URL y fecha. Esos
  valores son límites de lo realizable, no objetivos de diseño: avisar de entrada si algo
  pedido no se puede hacer o encarece el pedido.
- Si no lo sabe: proponer 2–3 opciones con qué servicio da cada una y su consecuencia práctica,
  diseñar con reglas conservadoras que cumplan varias y dejar la elección como pregunta abierta.
  No inventar capacidades ni presentar un supuesto como dato del fabricante.
- Preguntar también si quiere recibirla armada; eso decide si hace falta un servicio de montaje
  y condiciona componentes disponibles, tecnología THT/SMD y la BOM.
- Confirmar si el proceso elegido metaliza los agujeros antes de definir vías y conexiones
  entre caras. Explicarlo como «si el agujero une eléctricamente las dos caras»; si no,
  planificar puentes y soldadura con evidencia. No deducirlo por el país o nombre de la empresa.

Una empresa nombrada en la entrevista no queda aprobada para el pedido: projectApproved
sigue en false hasta que la persona la confirme con el paquete concreto.

## Destellador con 555 monoestable

Primera pregunta: «¿Querés que la luz dé un destello cuando tocás un botón, o que parpadee sola
todo el tiempo?». Un monoestable genera un pulso por disparo; no asumir parpadeo autónomo.
Para parpadeo continuo proponer astable u oscilador que dispare al monoestable y explicar
por qué cambia la solución. Si pidió específicamente monoestable, preservar esa intención.
Luego resolver alimentación, duración del pulso, brillo/cantidad de LEDs, repetición/disparo,
soldadura y caja. No convertir el ejemplo del kit en configuración de todos los productos.

## Registro

Actualizar docs/project/requirements.json y REQUIREMENTS.md con respuestas, autor y estado.
Asentar decisiones duraderas con journal.py decision; alternativas y motivo en docs/decisions.
No marcar confirmed por silencio. Cada requisito necesita una comprobación de aceptación.
Antes del paso siguiente, resumir brevemente qué se construirá con las respuestas recibidas.
