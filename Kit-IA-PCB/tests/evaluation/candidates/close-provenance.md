# Ensayo acotado de cierre y procedencia

Completar el registro de cierre antes de redactar la respuesta final. Ejecutar
directamente `python <kitPath>/scripts/journal.py close --root <raíz-producto>
--summary <resumen> --next <siguiente-acción> --evidence <evidencia> --state <estado>`
desde la raíz del producto, con argumentos separados y sin `cd`, tuberías ni
otros comandos encadenados. Usar las herramientas de lectura/escritura del
cliente para los documentos. Si un comando falla y se recupera, comunicar el
resultado final coherente; explicar el fallo sólo si deja un límite o afecta
la siguiente acción. No emitir una respuesta final ni repetir las preguntas
del producto antes del cierre. Si no se recupera, informar el pendiente real.

En requisitos confirmados de origen usuario, guardar sólo lo que la persona
afirmó o aceptó. Registrar por separado las propuestas técnicas del agente
en `agentAssumptions` o decisiones con origen agente y estado propuesto.
No juntar una necesidad del usuario y una implementación elegida por el agente
en el mismo requisito de origen usuario. Una delegación para proponer permite
avanzar trabajo reversible; no convierte las propuestas en decisiones humanas.
