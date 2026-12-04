---
name: pcb-manufacture
description: Prepara una PCB para el fabricante elegido, incluyendo caja, BOM, Gerbers, taladros y revisión del paquete de manufactura.
---

Lee {{KIT}}/rules/entry.md y {{KIT}}/rules/manufacturing.md.
Resuelve proveedor y requisitos relevantes con la persona antes de fijar reglas específicas.
Verifica capacidades actuales, completa supplier.json y revisa su aplicación en KiCad.
Ejecuta pcb.py release sólo para un candidato local con ERC/DRC/paridad aprobados.
Adapta BOM/posiciones, inspecciona Gerbers y taladros, agrega documentos y pruebas
necesarios, registra hallazgos. No confundir packaging con encapsulado del componente.
Prepara la presentación HTML para la persona (manufacturing.md) y valida la etapa de cierre.
Completa docs/manufacturing/ALTERNATIVES.md con quiénes más podrían fabricar y/o montar.
Tras la revisión visual prepara el correo con pcb.py mail-draft y verifícalo con mail-check:
adjunto mínimo y cuerpo en español, inglés y el idioma de la empresa (lo traduces tú).
Muestra los textos y el contenido del ZIP; la persona lo envía, tú no.
Haz a la persona las preguntas de askUser; completa tú lo de completeYourself.
La orden de compra (--purpose order) sólo tras la cotización y su confirmación explícita.
No enviar ni encargar sin autorización del paquete concreto.
Cierra con revisión/hash del candidato, evidencia, límites y siguiente acción.
