"""Local e-mail draft and attachment for the chosen manufacturer. Nothing is sent or uploaded."""
from __future__ import annotations
import csv
import hashlib
import io
import re
import unicodedata
import zipfile
from common import atomic, digest, hardware_snapshot, inside, json_text, now, project, read_json, stamp

SPECS = [("layers", "Capas", "Layers"), ("dimensionsMm", "Dimensiones (mm)", "Dimensions (mm)"),
         ("thicknessMm", "Espesor (mm)", "Thickness (mm)"), ("material", "Material base", "Base material"),
         ("copper", "Cobre", "Copper weight"), ("surfaceFinish", "Acabado superficial", "Surface finish"),
         ("solderMask", "Máscara antisoldante", "Solder mask"), ("silkscreen", "Serigrafía", "Silkscreen")]
ORDER = [("quoteReference", "Cotización", "Quotation"), ("quoteDate", "Fecha de la cotización", "Quotation date"),
         ("unitPrice", "Precio unitario", "Unit price"), ("total", "Total acordado", "Agreed total"),
         ("leadTime", "Plazo informado", "Stated lead time")]
PENDING = {"es": "[PENDIENTE: {}]", "en": "[PENDING: {}]"}
MARKER = "[[TRADUCCION-PENDIENTE]]"
LIMIT = ("Borrador local: nadie lo envió. Enviar o subir el diseño requiere que la persona "
         "autorice este paquete concreto.")
ORDER_LIMIT = (" La autorización registrada es lo que declaró el agente: el script no puede comprobar "
               "que una persona la dio. No incluye datos de pago.")
# What only the person can decide, asked without internal names. Anything else the agent
# completes from the design or from the manufacturer's official source.
ASK = {
    "quantity": "¿Cuántas placas querés pedir?",
    "services": "¿Querés recibir sólo las placas o también armadas con sus componentes?",
    "request.shipTo": "¿A qué ciudad y país hay que enviarlas?",
    "sender.name": "¿Con qué nombre firmamos el correo?",
    "contact.email": "¿Tenés el correo de contacto de la empresa? Si no, lo busco en su sitio oficial.",
    "contact.language": "¿En qué idioma atiende la empresa? Si no lo sabés, lo confirmo en su sitio oficial.",
    "request.specs.surfaceFinish": "¿Qué terminación querés en los contactos? Si no sabés, te propongo una según los componentes.",
    "request.specs.solderMask": "¿De qué color querés la placa? El verde es el más habitual.",
    "request.specs.silkscreen": "¿De qué color querés las letras impresas? Lo habitual es blanco.",
    "request.order.quoteReference": "¿Qué número o referencia tiene la cotización que te enviaron?",
    "request.order.quoteDate": "¿Qué fecha tiene esa cotización?",
    "request.order.quantity": "¿Qué cantidad figura en la cotización?",
    "request.order.unitPrice": "¿Cuál es el precio por placa que te cotizaron?",
    "request.order.total": "¿Cuál es el precio total, con envío?",
    "request.order.currency": "¿En qué moneda está la cotización?",
    "request.order.leadTime": "¿Qué plazo de entrega te indicaron?",
    "sender.address": "¿A qué dirección completa hay que enviar el pedido?",
    "authorization": "¿Confirmás este pedido tal como figura en el borrador: empresa, cantidad, total y archivos adjuntos?"}
TEXT = {
    "es": {
        "to": "Para", "subject": "Asunto", "title": "Solicitud de cotización - PCB \"{board}\" ({rev}) - {qty} unidades",
        "hello": "Hola, equipo de {supplier}:",
        "ask": "Quisiera solicitar una cotización para {services} de la placa de circuito impreso adjunta.",
        "data": "Datos de la placa", "board": "Placa", "ref": "Referencia del paquete", "qty": "Cantidad",
        "attachment": "Adjunto", "file": "Archivo", "contents": "Contenido",
        "confirm": "¿Podrían confirmarme lo siguiente?",
        "questions": ["Si la placa puede fabricarse con su proceso estándar o qué cambios necesitarían.",
                      "Precio unitario y total, con envío a {ship}.", "Plazo de producción y de entrega.",
                      "Qué información necesitan y falta en este mensaje."],
        "notes": "Notas", "only": "Este mensaje es sólo un pedido de cotización; no es una orden de compra.",
        "thanks": "Muchas gracias,",
        "services": ["la fabricación", "la fabricación y el montaje",
                     "la fabricación, la compra de componentes y el montaje"],
        "gerbers": "archivos Gerber, taladros Excellon en mm (metalizados y no metalizados por separado) y mapa de taladros",
        "assembly": "lista de materiales (BOM) y archivo de posiciones de componentes",
        "schematic": "esquemático en PDF",
        "order_title": "Orden de compra - PCB \"{board}\" ({rev}) - {qty} unidades - cotización {quote}",
        "order_ask": "Confirmo el pedido de {services} de la placa de circuito impreso adjunta, según su cotización {quote} del {date}.",
        "order_data": "Pedido", "address": "Dirección de envío", "order_confirm": "Les pido que me confirmen:",
        "order_questions": ["Que aceptan el pedido en estas condiciones.",
                            "Los datos para el pago o la factura proforma.",
                            "La fecha estimada de producción y de entrega.",
                            "Que fabricarán exactamente los archivos adjuntos (mismo SHA-256)."],
        "order_only": "Este pedido vale únicamente para los archivos adjuntos y las condiciones indicadas arriba."},
    "en": {
        "to": "To", "subject": "Subject", "title": "Quotation request - PCB \"{board}\" ({rev}) - {qty} pcs",
        "hello": "Hello {supplier} team,",
        "ask": "I would like to request a quotation for {services} of the attached printed circuit board.",
        "data": "Board data", "board": "Board", "ref": "Package reference", "qty": "Quantity",
        "attachment": "Attachment", "file": "File", "contents": "Contents",
        "confirm": "Could you please confirm the following?",
        "questions": ["Whether the board can be manufactured with your standard process, or which changes you would need.",
                      "Unit and total price, including shipping to {ship}.", "Production and delivery time.",
                      "Any information you need that is missing from this message."],
        "notes": "Notes", "only": "This message is a request for quotation only; it is not a purchase order.",
        "thanks": "Thank you,",
        "services": ["fabrication", "fabrication and assembly", "fabrication, component sourcing and assembly"],
        "gerbers": "Gerber files, Excellon drill files in mm (plated and non-plated holes in separate files) and drill map",
        "assembly": "bill of materials (BOM) and component placement file",
        "schematic": "schematic in PDF",
        "order_title": "Purchase order - PCB \"{board}\" ({rev}) - {qty} pcs - quotation {quote}",
        "order_ask": "I confirm the order for {services} of the attached printed circuit board, according to your quotation {quote} dated {date}.",
        "order_data": "Order", "address": "Shipping address", "order_confirm": "Please confirm:",
        "order_questions": ["That you accept the order under these conditions.",
                            "The payment details or the pro forma invoice.",
                            "The estimated production and delivery dates.",
                            "That you will manufacture exactly the attached files (same SHA-256)."],
        "order_only": "This order is valid only for the attached files and the conditions stated above."}}


def slug(text):
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-") or "pcb"


def squeeze(text):
    return " ".join(text.split())


def empty(value):
    return value in (None, "", [], {})


def remap(source, mapping, label, problems):
    """Keep only the mapped columns, in mapping order, renamed to the supplier's headers."""
    if not isinstance(mapping, dict) or not mapping or not all(
            isinstance(k, str) and isinstance(v, str) and v for k, v in mapping.items()):
        problems.append(f"{label}: completar en supplier.json el mapeo {{columna exportada: encabezado del proveedor}}.")
        return None
    rows = list(csv.reader(io.StringIO(source.read_text(encoding="utf-8-sig"))))
    absent = [k for k in mapping if not rows or k not in rows[0]]
    if absent:
        problems.append(f"{label}: columnas que no existen en la exportación: {', '.join(absent)}. "
                        f"Disponibles: {', '.join(rows[0]) if rows else 'ninguna'}.")
        return None
    index = [rows[0].index(k) for k in mapping]
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(mapping.values())
    for row in rows[1:]:
        writer.writerow([row[i] if i < len(row) else "" for i in index])
    return output.getvalue()


def render(lang, facts):
    t, order = TEXT[lang], facts["order"]
    services = t["services"][facts["level"]] if facts["level"] is not None else PENDING[lang].format("services")
    names = {"board": facts["board"], "rev": facts["rev"], "qty": facts["qty"][lang]}
    if order:
        names.update(quote=order["rows"][0][1][lang], date=order["rows"][1][1][lang])
    lines = [f"{t['to']}: {facts['email'][lang]}",
             f"{t['subject']}: " + t["order_title" if order else "title"].format(**names),
             "", t["hello"].format(supplier=facts["supplier"]), "",
             t["order_ask" if order else "ask"].format(services=services, **names), "",
             t["data"], f"- {t['board']}: {facts['board']}", f"- {t['ref']}: {facts['rev']}",
             f"- {t['qty']}: {facts['qty'][lang]}"]
    lines += [f"- {label[lang]}: {value[lang]}" for label, value in facts["specs"]]
    if order:
        lines += ["", t["order_data"]] + [f"- {label[lang]}: {value[lang]}" for label, value in order["rows"]]
    contents = [t["gerbers"]] + ([t["assembly"]] if facts["assemblyFiles"] else []) + (
        [t["schematic"]] if facts["schematic"] else [])
    lines += ["", t["attachment"], f"- {t['file']}: {facts['zip']} ({facts['size']})",
              f"- SHA-256: {facts['sha256']}", f"- {t['contents']}: " + "; ".join(contents) + "."]
    if order:
        lines += ["", t["address"]] + order["address"][lang].splitlines()
        lines += ["", t["order_confirm"]] + [f"{n}. {q}" for n, q in enumerate(t["order_questions"], 1)]
    else:
        lines += ["", t["confirm"]]
        lines += [f"{n}. " + q.format(ship=facts["ship"][lang]) for n, q in enumerate(t["questions"], 1)]
    if facts["notes"].get(lang):
        lines += ["", t["notes"], facts["notes"][lang].strip()]
    lines += ["", t["order_only" if order else "only"], "", t["thanks"]]
    lines += [x[lang] if isinstance(x, dict) else x for x in facts["sender"]]
    return "\n".join(lines) + "\n"


def draft(root, candidate, profile_path="docs/manufacturing/supplier.json", include_schematic=False, sender=None,
          purpose="quote", quote_mail=None):
    root, _, _ = project(root)
    if purpose not in ("quote", "order"):
        raise ValueError("--purpose admite quote u order.")
    folder = inside(root, candidate)
    if folder.parent != root / "releases" or not folder.is_dir():
        raise ValueError("Indica un candidato de releases/ generado por pcb.py release.")
    manifest = read_json(folder / "manifest.json")
    if not manifest or manifest.get("status") != "candidate-not-sent" or not isinstance(manifest.get("files"), dict):
        raise ValueError("El candidato no tiene un manifiesto válido.")
    supplier = read_json(inside(root, profile_path)) or {}
    if supplier.get("projectApproved") is not True or not supplier.get("name"):
        raise ValueError("El usuario debe haber elegido y aprobado el fabricante antes de preparar el correo.")
    if supplier["name"] != manifest.get("supplier"):
        raise ValueError("El candidato se preparó para otro fabricante. Genera un candidato nuevo.")
    problems, warnings, missing, payload = [], [], [], {}

    def take(rel):
        path = inside(folder, rel)
        if not path.is_file() or digest(path) != manifest["files"].get(rel):
            raise ValueError(f"El candidato cambió después de generarse ({rel}). Repite pcb.py release.")
        return path

    def need(value, key, hint=""):
        if empty(value):
            missing.append(key)
            problems.append(f"Falta {key}{hint}.")
            return {lang: mark.format(key) for lang, mark in PENDING.items()}
        return {"es": str(value), "en": str(value)}

    exports = sorted(k for k in manifest["files"] if k.startswith(("gerbers/", "drill/")))
    if not any(k.startswith("gerbers/") for k in exports) or not any(k.startswith("drill/") for k in exports):
        raise ValueError("El candidato no contiene Gerbers y taladros.")
    for rel in exports:
        payload[rel] = take(rel).read_bytes()
    services = supplier.get("services") if isinstance(supplier.get("services"), dict) else {}
    assembly, sourcing = services.get("assembly") is True, services.get("componentSourcing") is True
    level = 2 if assembly and sourcing else 1 if assembly else 0 if services.get("fabrication") is True else None
    if level is None:
        missing.append("services")
        problems.append("Indicar en supplier.json services qué se pide: fabrication, assembly, componentSourcing.")
    if sourcing and not assembly:
        problems.append("services.componentSourcing sólo tiene sentido junto con assembly.")
    if assembly:
        for rel, key, label in (("bom.csv", "bomMapping", "BOM"), ("positions.csv", "positionMapping", "Posiciones")):
            text = remap(take(rel), supplier.get(key), label, problems)
            if text is not None:
                payload[rel] = text.encode("utf-8")
    if include_schematic:
        payload["schematic.pdf"] = take("schematic.pdf").read_bytes()
    request = supplier.get("request") if isinstance(supplier.get("request"), dict) else {}
    contact = supplier.get("contact") if isinstance(supplier.get("contact"), dict) else {}
    values = request.get("specs") if isinstance(request.get("specs"), dict) else {}
    board = str(request.get("boardName") or root.name)
    rev = folder.name.split("-")[0][:15]
    qty = need(supplier.get("quantity"), "quantity")
    specs = [({"es": es, "en": en}, need(values.get(key), "request.specs." + key)) for key, es, en in SPECS]
    known = [f"{en}: {values[key]}" for key, _, en in SPECS if not empty(values.get(key))]
    layers = (read_json(folder / "supplier.json") or {}).get("gerberLayers") or []
    copper = sum(1 for layer in layers if str(layer).endswith(".Cu"))
    if layers and str(values.get("layers", "")).strip().isdigit() and int(str(values["layers"]).strip()) != copper:
        problems.append(f"request.specs.layers ({values['layers']}) no coincide con las capas de cobre "
                        f"exportadas en el candidato ({copper}).")
    if layers and supplier.get("gerberLayers") != layers:
        warnings.append("gerberLayers cambió en supplier.json después de generar el candidato.")
    payload["README.txt"] = ("\n".join(
        [f"PCB manufacturing data - {board} ({rev})", "",
         "Units: mm. Gerber and Excellon drill files exported from KiCad.",
         "Drill: plated (PTH) and non-plated (NPTH) holes in separate files; drill map included.",
         "Exported layers: " + ", ".join(map(str, layers)), ""] + known +
        ["", "Files:"] + ["- " + rel for rel in sorted(payload)] +
        ["", "SHA256SUMS.txt lists the hash of every file in this package."]) + "\n").encode("utf-8")
    sums = "".join(f"{hashlib.sha256(payload[rel]).hexdigest()}  {rel}\n" for rel in sorted(payload))
    payload["SHA256SUMS.txt"] = sums.encode("utf-8")
    if manifest.get("sources") != hardware_snapshot(root):
        warnings.append("El hardware cambió desde este candidato: el adjunto no refleja el diseño actual.")
    out = root / "releases" / f"{folder.name}-mail-{stamp()}"
    out.mkdir(parents=True)
    temporary = out / "attachment.tmp"
    with zipfile.ZipFile(temporary, "x", zipfile.ZIP_DEFLATED) as archive:
        for rel in sorted(payload):  # fixed order and dates keep the cited hash reproducible
            info = zipfile.ZipInfo(rel, (1980, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            archive.writestr(info, payload[rel])
    sha, size = digest(temporary), temporary.stat().st_size
    name = f"{slug(board)}-{rev}-{sha[:8]}.zip"
    temporary.replace(out / name)
    limit = contact.get("maxAttachmentMB")
    megabytes = size / 1048576
    if isinstance(limit, (int, float)) and megabytes > limit:
        problems.append(f"El adjunto pesa {megabytes:.1f} MB y supera el límite registrado ({limit} MB).")
    elif not isinstance(limit, (int, float)):
        warnings.append(f"El adjunto pesa {max(1, round(size / 1024))} kB; confirmar el límite del proveedor y de tu correo.")
    language = str(contact.get("language") or "").strip().lower()
    if not re.fullmatch(r"[a-z]{2,3}(-[a-z0-9]+)*", language):
        missing.append("contact.language")
        problems.append("Falta contact.language (código como en, de, zh): preguntarlo o tomarlo de la fuente "
                        "oficial; no inferirlo del dominio ni del país.")
        language = ""
    elif not contact.get("languageSource"):
        problems.append("Falta contact.languageSource (URL oficial o «usuario»).")
    if contact.get("email") and not contact.get("emailSource"):
        problems.append("Falta contact.emailSource: la dirección debe venir de una fuente oficial con URL.")
    local = read_json(root / ".pcb-local/sender.json", {}) or {}
    sender = {**local, **{k: v for k, v in (sender or {}).items() if v}}
    signature = [need(sender.get("name"), "sender.name", " (--sender-name o .pcb-local/sender.json)")]
    signature += [str(sender[k]) for k in ("company", "contact") if sender.get(k)]
    notes = request.get("notes") if isinstance(request.get("notes"), dict) else {}
    if notes and not all(notes.get(lang) for lang in ("es", "en")):
        problems.append("request.notes debe tener el mismo texto en es y en.")
    order, authorization = None, None
    if purpose == "order":
        # A purchase needs the supplier's quote on record, the same files that were quoted and an
        # explicit authorization for this exact package. Payment data is never stored or written.
        data = request.get("order") if isinstance(request.get("order"), dict) else {}
        quoted = need(data.get("quantity"), "request.order.quantity")
        if not empty(data.get("quantity")) and str(data["quantity"]) != str(supplier.get("quantity")):
            problems.append("request.order.quantity (lo cotizado) no coincide con quantity (lo que se pide).")
        currency = need(data.get("currency"), "request.order.currency")
        rows = []
        for key, es, en in ORDER:
            value = need(data.get(key), "request.order." + key)
            if key in ("unitPrice", "total"):
                value = {lang: f"{value[lang]} {currency[lang]}" for lang in value}
            rows.append(({"es": es, "en": en}, value))
        order = {"rows": rows, "quoted": quoted, "address": need(
            sender.get("address"), "sender.address", " (--sender-address o .pcb-local/sender.json)")}
        quote = None
        if quote_mail:
            previous = inside(root, quote_mail)
            quote = read_json(previous / "mail-manifest.json") if previous.parent == root / "releases" else None
        if not quote or quote.get("purpose") != "quote" or quote.get("supplier") != supplier["name"]:
            problems.append("Indicar con --quote-mail la carpeta del pedido de cotización hecho a este fabricante.")
        elif quote["attachment"]["sha256"] != sha:
            problems.append("El adjunto no es idéntico al que se cotizó; usar el mismo candidato y las mismas opciones.")
        authorization = {"by": data.get("authorizedBy"), "at": data.get("authorizedAt"),
                         "sha256": data.get("authorizedSha256")}
        if empty(authorization["by"]) or empty(authorization["at"]) or authorization["sha256"] != sha:
            missing.append("authorization")
            problems.append("Falta la autorización de la persona para este paquete exacto: tras su confirmación "
                            "en la conversación, registrar request.order.authorizedBy («usuario»), authorizedAt y "
                            f"authorizedSha256 = {sha}.")
    facts = {"supplier": supplier["name"], "board": board, "rev": rev, "qty": qty, "specs": specs, "level": level,
             "email": need(contact.get("email"), "contact.email"), "order": order,
             "ship": need(request.get("shipTo"), "request.shipTo") if not order else None,
             "zip": name, "sha256": sha, "size": f"{megabytes:.2f} MB" if megabytes >= 1 else f"{size / 1024:.0f} kB",
             "assemblyFiles": "bom.csv" in payload and "positions.csv" in payload,
             "schematic": include_schematic, "notes": notes, "sender": signature}
    languages = {"es": "generated", "en": "generated"}
    for lang in ("es", "en"):
        atomic(out / f"email.{lang}.txt", render(lang, facts))
    if language and language.split("-")[0] not in ("es", "en"):
        languages[language] = "pending-translation"
        atomic(out / f"email.{language}.txt", "\n".join([
            MARKER, f"Reemplazar TODO este archivo por la traducción de email.en.txt al idioma «{language}».",
            "Hacerlo recién cuando mail-draft no informe pendientes.",
            "- Mantener sin cambios el nombre del ZIP, el SHA-256, la cantidad y los valores técnicos,",
            "  cada uno en su línea «etiqueta: valor» con el valor al final, como en el original.",
            "- Terminar con una línea, en ese idioma, que diga que ante diferencias vale la versión en inglés,",
            "  y debajo el texto completo de email.en.txt sin modificar.",
            "- Es una traducción del agente, no revisada por un hablante nativo: decírselo a la persona.",
            "Luego ejecutar pcb.py mail-check."]) + "\n")
    stated = [qty] + [value for _, value in specs] + ([value for _, value in order["rows"]] if order else [])
    required = {"identifiers": [name, sha], "values": [v["en"] for v in stated if "[PENDING" not in v["en"]]}
    if order and "[PENDING" not in order["address"]["en"]:
        required["values"] += [line.strip() for line in order["address"]["en"].splitlines() if line.strip()]
    record = {"schemaVersion": 1, "status": "draft-not-sent", "purpose": purpose, "createdAt": now(),
              "candidate": folder.name, "supplier": supplier["name"],
              "attachment": {"name": name, "sha256": sha, "bytes": size, "files": sorted(payload)},
              "languages": languages, "facts": required, "problems": problems, "warnings": warnings,
              "complete": not problems and all(v == "generated" for v in languages.values()),
              "limit": LIMIT + (ORDER_LIMIT if order else "")}
    if order:
        record.update(quoteMail=str(quote_mail or ""), authorization=authorization)
    atomic(out / "mail-manifest.json", json_text(record))
    return {"status": record["status"], "purpose": purpose, "folder": out.relative_to(root).as_posix(),
            "attachment": name, "sha256": sha, "languages": languages, "complete": record["complete"],
            "passed": not problems, "problems": problems,
            "askUser": [ASK[key] for key in missing if key in ASK],
            "completeYourself": [key for key in missing if key not in ASK],
            "warnings": warnings, "next": "Completar pendientes y ejecutar pcb.py mail-check --mail <carpeta>.",
            "limit": record["limit"]}


def own_part(text, reference):
    """Text that precedes the unmodified English reference closing a translated body."""
    lines = text.splitlines()
    for index in range(len(lines)):
        if squeeze("\n".join(lines[index:])) == reference:
            return "\n".join(lines[:index])
    return None


def kept(value, text):
    """A value must close its own line: 25 is not satisfied by 250, 1.25 or a list number."""
    return re.search(r"(?m)(?<![0-9A-Za-z.,])" + re.escape(value) + r"[ \t]*$", text) is not None


def verify(root, mail):
    root, _, _ = project(root)
    folder = inside(root, mail)
    data = read_json(folder / "mail-manifest.json")
    if folder.parent != root / "releases" or not data or data.get("status") != "draft-not-sent":
        raise ValueError("Indica una carpeta de correo generada por pcb.py mail-draft.")
    problems = ["Regenerar con mail-draft tras resolver: " + p for p in data.get("problems", [])]
    attachment = folder / data["attachment"]["name"]
    if not attachment.is_file() or digest(attachment) != data["attachment"]["sha256"]:
        problems.append("El adjunto falta o cambió; regenerar con mail-draft.")
    if data.get("purpose") == "order" and (data.get("authorization") or {}).get("sha256") != data["attachment"]["sha256"]:
        problems.append("La autorización registrada no corresponde a este adjunto.")
    english = folder / "email.en.txt"
    reference = squeeze(english.read_text(encoding="utf-8-sig").split("\n\n", 1)[-1]) if english.is_file() else ""
    facts = data.get("facts") if isinstance(data.get("facts"), dict) else {}
    for lang in data.get("languages", {}):
        path = folder / f"email.{lang}.txt"
        text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
        if not text.strip():
            problems.append(f"Falta email.{lang}.txt.")
            continue
        if MARKER in text:
            problems.append(f"email.{lang}.txt sigue sin traducir.")
            continue
        if "[PENDIENTE" in text or "[PENDING" in text:
            problems.append(f"email.{lang}.txt tiene datos pendientes.")
        part = text
        if lang not in ("es", "en"):
            # The appended English already holds every fact; only the translated part proves anything.
            part = own_part(text, reference) if reference else None
            if not part or not part.strip():
                problems.append(f"email.{lang}.txt debe ser la traducción seguida, en líneas propias, "
                                "del texto de email.en.txt sin modificar.")
                continue
        lost = [x for x in facts.get("identifiers", []) if x not in part]
        lost += [x for x in facts.get("values", []) if not kept(x, part)]
        if lost:
            problems.append(f"email.{lang}.txt debe conservar en líneas «etiqueta: valor»: {', '.join(lost)}.")
    return {"status": "draft-not-sent", "purpose": data.get("purpose", "quote"), "passed": not problems,
            "readyForAuthorization": not problems, "problems": problems, "warnings": data.get("warnings", []),
            "translations": [lang for lang in data.get("languages", {}) if lang not in ("es", "en")],
            "limit": data.get("limit", LIMIT)}
