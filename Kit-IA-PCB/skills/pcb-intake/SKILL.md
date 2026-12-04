---
name: pcb-intake
description: Inicia un proyecto de electrónica o aclara un producto nuevo antes de crear su esquemático y PCB en KiCad.
---

Lee {{KIT}}/rules/entry.md y {{KIT}}/rules/interview.md. Detecta raíz y estado de instalación.
En un producto nuevo, usa la bienvenida de entry.md una sola vez; si ya describió su idea,
adapta la pregunta. Al retomar, resume el estado y el siguiente paso sin repetir la bienvenida.
Si ya hay pedido, identifica primero qué decisiones cambian el circuito y pregúntalas
en lenguaje sencillo. No diseñes hasta obtener las respuestas necesarias para ese paso.
Pregunta desde el inicio si ya sabe quién fabricará la placa y si la quiere armada; con su
respuesta registra los parámetros del fabricante en docs/manufacturing/supplier.json.
Si sólo pidió configurar, verifica herramientas y luego pide que describa el producto.
Registra requisitos y decisiones en docs/project y docs/decisions.
Para un destellador 555 monoestable, aclara pulso por disparo versus parpadeo continuo.
Planifica resultados y pruebas, actualiza PLAN/ROADMAP y cierra el handoff.
