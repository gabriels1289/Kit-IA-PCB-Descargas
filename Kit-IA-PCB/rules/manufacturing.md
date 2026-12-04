# Fabricación, caja y entrega

El fabricante se pregunta al inicio (interview.md) para conocer de antemano sus parámetros.
Volver a preguntar cuando una decisión posterior cambie las reglas o la BOM.
Si no eligió, proponer opciones con capacidades/costos actuales y dejar pendiente el pedido.
Verificar fuente oficial actual de ese proveedor y completar docs/manufacturing/supplier.json.
No fijar un único comerciante o sus límites en todo el kit.

Registrar placa rígida/flex, capas, espesor, material, cobre, stack, acabado, máscara,
serigrafía, mínimo y preferido de pistas/separación, anillo/vía, taladro, ranuras,
borde/cobre, tolerancias, panel, DFM, impedancia y pruebas. Para armado: lista de partes,
catálogo disponible, sustituciones, DNP, pasta, fiduciales, orientación y origen.
Para soldadura manual, revisar acceso del soldador, separación entre patas, superficie
expuesta de los pads y capacidad de unir ambas caras si no hay metalizado. Los mínimos
de fabricación no prueban soldabilidad manual: usar geometría y proceso reales, sin
copiar umbrales de otra placa. En módulos, cotejar la pieza/módulo exacto, su plano
y la tabla pin del símbolo → pad de la huella; no usar el encapsulado del chip interno
como sustituto de la geometría del módulo.
Que una web publique mínimos no demuestra que la combinación completa se fabrique al
precio previsto. Verificar condiciones del servicio elegido, fecha y revisión del pedido.

## Alternativas de fabricación y montaje

Al terminar el diseño, y antes de declarar listo el candidato, completar
docs/manufacturing/ALTERNATIVES.md con las empresas que podrían realizarlo además de la
elegida. Clasificar cada una por servicio: sólo fabricación de la placa; fabricación y
montaje; o servicio completo que además compra los componentes. Si la persona suelda a mano
basta una alternativa de fabricación; si la quiere armada, incluir al menos una que monte.

Para cada empresa registrar URL oficial, fecha de consulta, servicio, y si el diseño terminado
cabe en sus capacidades publicadas (capas, medidas, pistas/separación, taladros, acabado,
componentes y cantidad mínima) o qué habría que cambiar. Indicar qué no se pudo comprobar.
Es una lista de candidatos con fuente, no una recomendación comercial ni una cotización:
no afirmar precios, plazos ni compatibilidad sin la fuente consultada, y no enviar el diseño
a ningún portal para averiguarlo. Las alternativas no reemplazan al proveedor aprobado.

## Packaging del producto

Proponer una caja comercial o diseño a medida según tamaño/costo/uso. Planear acceso a
botones/LEDs/conectores, fijación, alturas, holguras, ventilación, esfuerzos y montaje.
Verificar interferencias PCB/caja en 3D y dimensionalmente; no afirmar IP/clase de aislamiento
sin ensayo. Documentar material, tornillos, etiqueta, polaridad, revisión y modo de uso.
Distinguir caja del producto y embalaje para transporte: protección mecánica/ESD/humedad
según componentes, identificación, instrucciones y repuestos cuando aplique.

## Paquete local

Ejecutar pcb.py check con schematic y board del mismo proyecto. Resolver ERC/DRC,
redes desconectadas, paridad y exclusiones; registrar revisión eléctrica/visual y matriz.
Preparar con pcb.py release: genera candidato con Gerbers de capas explícitas, taladros
separados PTH/NPTH y mapa, PDF de esquema, BOM genérica, posiciones, proveedor,
informes KiCad, manifiesto de hashes y ZIP. No lo marca como enviado ni listo para producción.

La BOM incluye la columna LCSC (vacía si la pieza no la tiene). Para un proveedor que
use ese catálogo, un ejemplo de mapeo en supplier.json (verificar sus encabezados vigentes):
bomMapping {"Reference": "Designator", "Value": "Comment", "Footprint": "Footprint",
"LCSC": "LCSC Part #"}; positionMapping {"Ref": "Designator", "PosX": "Mid X",
"PosY": "Mid Y", "Rot": "Rotation", "Side": "Layer"}. Rotaciones y lados se revisan a mano.

La BOM/posiciones genéricas necesitan adaptación al proveedor (encabezados, código de parte,
coordenadas, lados y rotaciones). Las pistas/capas deben corresponder al stack elegido:
incluir capas internas en multilayer, máscara y serigrafía usadas, pasta sólo para armado.
Abrir Gerber Viewer, superponer taladros, comprobar contorno, unidades/origen, capa por capa,
texto, orientación, dimensiones y no archivos duplicados/antiguos.
Comparar BOM, esquema y posiciones por referencia, cantidad, MPN y DNP.
Al preparar variantes, mantener separadas sus fuentes, BOM, posiciones y Gerbers;
identificar la revisión y los hashes de cada paquete. Una corrección posterior
invalida la revisión visual/DFM del paquete anterior: regenerar y revisar el nuevo.
No mezclar exportaciones antiguas con el diseño actual por compartir nombre.
El visor de montaje es evidencia de lo que muestra: un componente sin modelo 3D
no permite confirmar visualmente su centro, orientación o correspondencia con la
pieza real. Contrastar huella, pad 1, polaridad, origen y rotación con el plano del
fabricante y los archivos de posiciones; registrar lo que siga pendiente.
Un DFM externo usa sus propias comprobaciones. Si difiere de KiCad, conservar
ambos informes, localizar los objetos y contrastar la regla vigente del proveedor;
no trasladar un umbral de ese caso a todos los fabricantes.
Registrar revisión independiente cuando la complejidad lo amerite; integrar correcciones.
Añadir plano de fabricación/ensamble, apilado, notas, plan de pruebas y manual de uso según
el alcance. Si falta evidencia, conservar el estado de candidato.

## Correo al fabricante

Con el candidato ya revisado visualmente ejecutar pcb.py mail-draft --candidate releases/<candidato>.
Crea al lado una carpeta -mail- con el adjunto y los borradores. No envía nada, no usa la red
y no modifica el candidato. Luego pcb.py mail-check --mail <carpeta>.

Adjunto: sólo Gerbers, taladros, notas en inglés y hashes. Con montaje suma BOM y posiciones
con las columnas del proveedor: bomMapping y positionMapping son {columna exportada: encabezado
del proveedor} y definen qué columnas van y en qué orden; rotaciones y códigos de parte se siguen
revisando a mano. El esquemático sólo con --include-schematic si el proveedor lo pide. Nunca
incluye registros, verificación interna, el perfil del proveedor ni rutas del equipo.

Cuerpo: email.es.txt para que la persona sepa qué se envía, email.en.txt como referencia y,
si la empresa usa otro idioma, email.<idioma>.txt que traduce el agente. contact.language y
contact.email salen de la fuente oficial o de la persona, con su origen registrado; no inferir
el idioma por el dominio ni el país. Si la empresa usa español o inglés bastan esos dos textos.

Los datos salen de supplier.json: quantity, services, request.specs, request.shipTo y
request.notes (mismo texto en es y en). Escribir los valores técnicos en notación estándar
(FR-4, ENIG, 1 oz, green) para que sean idénticos en todos los idiomas. Lo que falte aparece
como [PENDIENTE] y deja el paquete incompleto: completar y repetir mail-draft antes de traducir.
mail-draft separa lo que falta: askUser trae preguntas ya redactadas en lenguaje simple para lo
que sólo decide la persona (usarlas tal cual, sin nombres internos) y completeYourself lista lo
que el agente completa desde el diseño o la fuente oficial, sin trasladárselo a la persona.
El nombre para la firma se pregunta: pasarlo con --sender-name o, si la persona lo prefiere,
guardarlo en .pcb-local/sender.json (local, no versionado). Los borradores llevan nombre, contacto
y dirección: las carpetas releases/*-mail-*/ quedan fuera de Git por defecto.

El texto es un pedido de cotización, no una orden de compra; el costo se autoriza después de
la respuesta. mail-check comprueba el adjunto, que no queden pendientes, que cada idioma conserve
nombre del ZIP, SHA-256, cantidad y valores, y que la traducción termine con el texto en inglés,
que prevalece ante diferencias. La traducción es del agente y no la revisó un hablante nativo:
decirlo. Mostrar a la persona los textos y el contenido del ZIP; ella lo envía desde su correo.
El agente no envía correos ni sube el diseño a un portal.

Orden de compra: sólo con --purpose order y después de recibir la cotización. Registrar en
request.order lo que respondió la empresa (quoteReference, quoteDate, quantity, unitPrice, total,
currency, leadTime) e indicar con --quote-mail la carpeta del pedido de cotización: el adjunto
debe ser idéntico, con el mismo SHA-256, al que se cotizó. Mostrar a la persona empresa, cantidad,
total y hash, y sólo tras su confirmación explícita en la conversación registrar authorizedBy
(«usuario», sin nombre propio: supplier.json se versiona), authorizedAt y authorizedSha256. El script no puede comprobar que una persona autorizó: no completar
esos campos por inferencia ni por silencio. La dirección de envío es un dato personal: va con
--sender-address o en .pcb-local/sender.json. Nunca escribir datos de pago. El resultado sigue
siendo un borrador no enviado y pasa por mail-check igual que la cotización.
Si la respuesta de la empresa cambia una especificación (acabado, espesor, cantidad), al
actualizar supplier.json cambia también el adjunto, porque sus notas incluyen esos valores, y
la orden se rechaza por no ser idéntica a lo cotizado. Generar entonces un nuevo pedido de
cotización con los valores acordados, mostrárselo a la persona y usar esa carpeta en --quote-mail.

## Presentación para la persona

En la etapa de cierre (stages.md) preparar una página HTML local y autónoma (sin conexión
ni hosting) en docs/presentation/index.html: resumen del producto, esquemático y placa
en imagen, lista de componentes con ciclo de vida y reemplazos, decisiones, pruebas
hechas y pendientes, y el estado del candidato con su hash. Sólo hechos con evidencia.

## Envío y recepción

Antes de pedir: mostrar revisión/hash del paquete, cantidades, proveedor, costo y entregables
concretos; autorización de la persona para el envío/compra. No cargar diseños a un servicio
ni crear GitHub público sólo para «hacer backup». Ante rechazo del portal, conservar
respuesta y cambiar el candidato, repetir verificaciones y generar nueva revisión.
Tras recibir placas: inspección/medición/puesta en marcha y ensayo de aceptación antes de
afirmar funcionamiento. Registrar lote, defectos, evidencia y acciones correctivas.
