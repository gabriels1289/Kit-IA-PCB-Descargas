"""KiCad checks, pin-level context, a local manufacturing candidate and its e-mail draft."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
import mailpack
from common import (atomic, digest, hardware_snapshot, identity, inside, json_text, kicad_cli,
                    now, project, read_json, run, stamp, utf8_io)


def portable(root, value):
    """Paths relative to the product: records and logs carry no user or machine folders."""
    text = str(value)
    path = Path(text)
    if not path.is_absolute():
        return text
    try:
        return path.resolve().relative_to(root).as_posix() + ("/" if text.endswith(("/", "\\")) else "")
    except ValueError:
        return path.name


def command(cli, root, output, args, timeout=180):
    result = run([cli, *args], root, timeout)
    text = result.stdout + result.stderr
    for absolute in sorted({str(root), root.as_posix()}, key=len, reverse=True):
        text = text.replace(absolute, ".")
    atomic(output, text)
    return {"command": ["kicad-cli", *(portable(root, x) for x in args)], "exitCode": result.returncode}


def report_summary(name, path):
    data = read_json(path)
    if not isinstance(data, dict):
        raise ValueError(f"Informe {name} ausente o ilegible.")
    groups = {}
    if name == "erc":
        if not isinstance(data.get("sheets"), list):
            raise ValueError("Informe ERC sin hojas.")
        groups["violations"] = []
        for sheet in data["sheets"]:
            if not isinstance(sheet, dict) or not isinstance(sheet.get("violations"), list):
                raise ValueError("Informe ERC con hoja inválida.")
            groups["violations"].extend(sheet["violations"])
    else:
        for key in ("violations", "unconnected_items", "schematic_parity"):
            if not isinstance(data.get(key), list):
                raise ValueError(f"Informe DRC sin {key}.")
            groups[key] = data[key]
    issues = [item for group in groups.values() for item in group]
    if any(not isinstance(item, dict) for item in issues):
        raise ValueError(f"Informe {name} con hallazgo inválido.")
    severity = Counter(str(item.get("severity") or "unknown") for item in issues)
    kinds = Counter(str(item.get("type") or "unknown") for item in issues)
    common_types = sorted(kinds.items(), key=lambda pair: (-pair[1], pair[0]))
    return {"total": len(issues), "byGroup": {key: len(value) for key, value in groups.items()},
            "bySeverity": dict(sorted(severity.items())),
            "topTypes": [{"type": key, "count": count} for key, count in common_types[:10]],
            "moreTypes": max(0, len(common_types) - 10)}


def check(root, schematic, board):
    root, _, _ = project(root)
    sch, pcb = inside(root, schematic), inside(root, board)
    if not sch.is_relative_to(root / "hardware") or not pcb.is_relative_to(root / "hardware"):
        raise ValueError("Guarda las fuentes y reglas de diseño dentro de hardware/ para registrar su procedencia.")
    if not sch.is_file() or not pcb.is_file() or sch.stem != pcb.stem or sch.parent != pcb.parent:
        raise ValueError("Esquemático y PCB deben existir y compartir carpeta y nombre de proyecto.")
    cli = kicad_cli()
    if not cli:
        raise ValueError("Falta KiCad CLI.")
    before = hardware_snapshot(root)
    folder = root / "docs/verification/runs" / stamp()
    folder.mkdir(parents=True)
    checks = {}
    for name, args in [
        ("erc", ["sch", "erc", "--format", "json", "--severity-all", "--exit-code-violations",
                 "-o", folder / "erc.json", sch]),
        ("drc", ["pcb", "drc", "--format", "json", "--severity-all", "--exit-code-violations",
                 "--schematic-parity", "--refill-zones", "-o", folder / "drc.json", pcb])
    ]:
        checks[name] = command(cli, root, folder / (name + ".log"), args)
        report = folder / (name + ".json")
        checks[name]["reportHash"] = digest(report) if report.is_file() else None
        if report.is_file():
            try:
                checks[name]["summary"] = report_summary(name, report)
            except (ValueError, KeyError, TypeError) as exc:
                checks[name]["reportError"] = str(exc)
    stable = before == hardware_snapshot(root)
    data = {"schemaVersion": 1, "checkedAt": now(), "sources": before,
            "report": (folder / "result.json").relative_to(root).as_posix(),
            "schematic": sch.relative_to(root).as_posix(), "board": pcb.relative_to(root).as_posix(),
            "kicadVersion": run([cli, "version"], root).stdout.strip(), "git": identity(root),
            "stable": stable, "checks": checks,
            "passed": stable and all(c["exitCode"] == 0 and c["reportHash"] and c.get("summary")
                                     for c in checks.values()),
            "limit": "ERC/DRC are not functional tests or IPC certification"}
    atomic(folder / "result.json", json_text(data))
    atomic(root / ".pcb-local/last-check.json", json_text(data))
    return data


def net_graph(root, schematic):
    root, _, _ = project(root)
    sch = inside(root, schematic)
    if not sch.is_relative_to(root / "hardware"):
        raise ValueError("El esquemático debe vivir dentro de hardware/.")
    cli = kicad_cli()
    if not cli or not sch.is_file():
        raise ValueError("Falta KiCad o el esquemático.")
    before = hardware_snapshot(root)
    folder = root / ".pcb-context"
    folder.mkdir(exist_ok=True)
    net = folder / "netlist.xml"
    result = command(cli, root, folder / "netlist.log",
                     ["sch", "export", "netlist", "--format", "kicadxml", "-o", net, sch])
    if result["exitCode"]:
        raise ValueError("No se exportó la netlist; revisa .pcb-context/netlist.log")
    xml = ET.parse(net).getroot()
    components = [{"ref": c.get("ref"), "value": c.findtext("value"), "footprint": c.findtext("footprint")}
                  for c in xml.findall("./components/comp")]
    nets = [{"name": n.get("name"), "pins": [{"ref": p.get("ref"), "pin": p.get("pin"),
             "function": p.get("pinfunction")} for p in n.findall("node")]}
            for n in xml.findall("./nets/net")]
    if before != hardware_snapshot(root):
        raise ValueError("Cambió el hardware mientras se exportaba; repite la consulta.")
    data = {"schemaVersion": 1, "builtAt": now(), "sources": before, "schematic": str(sch.relative_to(root)),
            "components": components, "nets": nets, "authority": "KiCad exported pin-level netlist"}
    atomic(folder / "pcb-graph.json", json_text(data))
    return {"components": len(components), "nets": len(nets), "output": ".pcb-context/pcb-graph.json"}


def query(root, component=None, net=None):
    root, _, _ = project(root)
    graph = read_json(root / ".pcb-context/pcb-graph.json")
    if not graph or graph.get("sources") != hardware_snapshot(root):
        raise ValueError("Grafo de hardware ausente o viejo. Ejecuta net-graph otra vez.")
    if not component and not net:
        raise ValueError("Indica --component o --net para recuperar sólo contexto relevante.")
    nets = [n for n in graph["nets"] if (net and n["name"] == net) or
            (component and any(p["ref"] == component for p in n["pins"]))]
    selected = []
    for item in nets[:12]:
        ordered = sorted(item["pins"], key=lambda p: (p["ref"] != component, p["ref"], p["pin"]))
        selected.append({**item, "pins": ordered[:12], "morePins": max(0, len(ordered) - 12)})
    refs = {p["ref"] for n in selected for p in n["pins"]}
    if component:
        refs.add(component)
    components = [c for c in graph["components"] if c["ref"] in refs]
    return {"components": components[:24], "moreComponents": max(0, len(components) - 24),
            "nets": selected, "moreNets": max(0, len(nets) - 12),
            "authority": graph["authority"], "schematic": graph["schematic"], "fresh": True,
            "limit": "A bounded slice; morePins/moreNets/moreComponents mark omitted data. Consult a specific net or source when needed."}


def backup(root):
    """Local copy of hardware/ with hashes, so a batch of direct writes can be undone by hand."""
    root, _, _ = project(root)
    source = inside(root, "hardware")
    if not source.is_dir():
        raise ValueError("No hay carpeta hardware/ para respaldar.")
    folder = inside(root, ".pcb-local/backups") / stamp()
    shutil.copytree(source, folder / "hardware")
    files = {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob("*")) if p.is_file()}
    atomic(folder / "manifest.json", json_text({"schemaVersion": 1, "createdAt": now(), "files": files}))
    return {"backup": folder.relative_to(root).as_posix(), "files": len(files)}


def release(root, schematic, board, profile_path):
    root, _, _ = project(root)
    profile = inside(root, profile_path)
    supplier = read_json(profile)
    supplier_hash = digest(profile) if profile.is_file() else None
    if not supplier or not supplier.get("verifiedAt") or not supplier.get("sourceUrl") or not supplier.get("name"):
        raise ValueError("Completa y verifica primero el perfil del fabricante elegido.")
    if supplier.get("projectApproved") is not True:
        raise ValueError("El usuario debe haber elegido el fabricante antes de preparar su paquete.")
    layers = supplier.get("gerberLayers")
    if not layers or "Edge.Cuts" not in layers:
        raise ValueError("El perfil necesita todas las capas de fabricación y Edge.Cuts.")
    data = check(root, schematic, board)
    if not data["passed"]:
        raise ValueError("ERC/DRC/paridad no pasaron. El paquete no se generó.")
    if net_graph(root, schematic)["components"] == 0:
        raise ValueError("No hay componentes en la netlist. No se genera un paquete vacío.")
    sch, pcb = inside(root, schematic), inside(root, board)
    cli = kicad_cli()
    folder = root / "releases" / (stamp() + "-candidate")
    folder.mkdir(parents=True)
    jobs = [
        ("gerbers", ["pcb", "export", "gerbers", "--layers", ",".join(layers),
                     "--use-drill-file-origin", "--check-zones", "-o", str(folder / "gerbers") + "/", pcb]),
        ("drill", ["pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot",
                   "--excellon-units", "mm", "--excellon-separate-th", "--generate-map",
                   "-o", str(folder / "drill") + "/", pcb]),
        ("schematic", ["sch", "export", "pdf", "-o", folder / "schematic.pdf", sch]),
        ("bom", ["sch", "export", "bom", "--fields", "Reference,Value,Footprint,MPN,Manufacturer,LCSC,QUANTITY,DNP",
                 "--exclude-dnp", "-o", folder / "bom.csv", sch]),
        ("positions", ["pcb", "export", "pos", "--format", "csv", "--units", "mm",
                       "--use-drill-file-origin", "--exclude-dnp", "-o", folder / "positions.csv", pcb])
    ]
    commands = []
    for name, args in jobs:
        result = command(cli, root, folder / (name + ".log"), args)
        commands.append(result)
        if result["exitCode"]:
            atomic(folder / "FAILED.json", json_text({"failed": name, "commands": commands}))
            raise ValueError(f"Exportación {name} falló; candidato incompleto en {folder.name}.")
    if data["sources"] != hardware_snapshot(root):
        raise ValueError("El hardware cambió durante la exportación. No se creó ZIP.")
    if digest(profile) != supplier_hash:
        raise ValueError("El perfil de fabricación cambió durante la exportación. No se creó ZIP.")
    shutil.copy2(inside(root, profile_path), folder / "supplier.json")
    report = inside(root, read_json(root / ".pcb-local/last-check.json")["report"])
    shutil.copytree(report.parent, folder / "verification")
    atomic(folder / "README.md",
        "# Candidato para revisión\n\nNo enviado ni encargado.\n\n"
        "Revisar visualmente Gerbers/taladros, capas, medidas, origen, BOM/MPN, DNP y rotaciones. "
        "Verificar reglas y condiciones del fabricante, apilado, impedancias, máscara, acabado, "
        "panelizado, presupuesto y dirección antes de autorizar un pedido.\n")
    manifest = {"schemaVersion": 1, "status": "candidate-not-sent", "createdAt": now(),
        "supplier": supplier["name"], "sources": data["sources"], "kicadVersion": data["kicadVersion"],
        "files": {p.relative_to(folder).as_posix(): digest(p) for p in folder.rglob("*") if p.is_file()},
        "commands": commands, "requiresVisualAndBomReview": True}
    atomic(folder / "manifest.json", json_text(manifest))
    zip_path = folder.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "x", zipfile.ZIP_DEFLATED) as archive:
        for file in folder.rglob("*"):
            if file.is_file():
                archive.write(file, file.relative_to(folder).as_posix())
    return {"status": manifest["status"], "zip": zip_path.relative_to(root).as_posix(),
            "sha256": digest(zip_path),
            "next": "Tras la revisión visual: pcb.py mail-draft --candidate " + folder.relative_to(root).as_posix()}


def main():
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cmd", choices=["check", "net-graph", "query", "backup", "release", "mail-draft", "mail-check"])
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--schematic")
    p.add_argument("--component")
    p.add_argument("--net")
    p.add_argument("--board")
    p.add_argument("--supplier", default="docs/manufacturing/supplier.json")
    p.add_argument("--candidate", help="Carpeta releases/<...>-candidate para mail-draft")
    p.add_argument("--mail", help="Carpeta releases/<...>-mail-<...> para mail-check")
    p.add_argument("--include-schematic", action="store_true", help="Sólo si el proveedor pide el esquemático")
    p.add_argument("--sender-name")
    p.add_argument("--sender-company")
    p.add_argument("--sender-contact")
    p.add_argument("--sender-address", help="Dirección de envío, sólo para --purpose order")
    p.add_argument("--purpose", choices=["quote", "order"], default="quote",
                   help="order redacta una orden de compra y exige cotización y autorización registradas")
    p.add_argument("--quote-mail", help="Carpeta -mail- del pedido de cotización, para --purpose order")
    a = p.parse_args()
    try:
        if a.cmd == "query":
            result = query(a.root, a.component, a.net)
        elif a.cmd == "backup":
            result = backup(a.root)
        elif a.cmd == "net-graph":
            if not a.schematic:
                raise ValueError("net-graph necesita --schematic.")
            result = net_graph(a.root, a.schematic)
        elif a.cmd == "mail-draft":
            if not a.candidate:
                raise ValueError("mail-draft necesita --candidate.")
            result = mailpack.draft(a.root, a.candidate, a.supplier, a.include_schematic, {
                "name": a.sender_name, "company": a.sender_company, "contact": a.sender_contact,
                "address": a.sender_address}, a.purpose, a.quote_mail)
        elif a.cmd == "mail-check":
            if not a.mail:
                raise ValueError("mail-check necesita --mail.")
            result = mailpack.verify(a.root, a.mail)
        else:
            if not a.board or not a.schematic:
                raise ValueError("Este comando necesita --schematic y --board.")
            result = (check(a.root, a.schematic, a.board) if a.cmd == "check" else
                      release(a.root, a.schematic, a.board, a.supplier))
        print(json_text(result))
        return 0 if result.get("passed", True) else 2
    except Exception as exc:
        print(f"Verificación/fabricación pendiente: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
