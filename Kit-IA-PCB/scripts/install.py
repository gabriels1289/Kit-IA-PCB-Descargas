"""Inspect, plan and run the existing project installer without requiring an agent."""
from __future__ import annotations

import argparse
from pathlib import Path
import platform
import shutil
import subprocess
import sys

# The inspection modes must not create __pycache__ in the copied kit.
sys.dont_write_bytecode = True

import bootstrap
from adapters import normalize_clients
from common import json_text, kicad_cli, read_json, run, utf8_io, uv_executable, venv_entry, venv_python


def inspect(root: Path, providers: list[str]) -> dict:
    root = root.resolve()
    report = {"schemaVersion": 1, "mode": "existing" if (root / ".pcb-kit/project.json").exists() else "new",
              "system": {"os": platform.system(), "architecture": platform.machine(),
                         "python": platform.python_version(), "packageManagers":
                         [name for name in ("winget", "brew", "apt", "dnf") if shutil.which(name)]},
              "checks": [], "actions": [], "configuredClients": [], "status": "OK"}

    def check(name, status, detail, action=None):
        report["checks"].append({"name": name, "status": status, "detail": detail})
        if action:
            report["actions"].append(action)

    if not root.is_dir() or root == bootstrap.KIT or not bootstrap.KIT.is_relative_to(root):
        check("projectRoot", "ERROR", "La raíz del producto debe contener este kit como subcarpeta.")
        report["status"] = "ERROR"
        return report
    config = read_json(root / ".pcb-kit/project.json", {})
    report["configuredClients"] = config.get("providers", [])
    check("project", "OK" if config else "WARNING", "Proyecto configurado" if config else "Proyecto nuevo",
          None if config else "Crear configuración local del producto")
    compatible_python = sys.version_info >= (3, 11)
    check("python", "OK" if compatible_python else "ERROR", "Python 3.11+ requerido")
    uv = uv_executable()
    check("uv", "OK" if uv else "WARNING", "Disponible" if uv else "uv no detectado",
          None if uv else "Instalar uv con el gestor oficial del sistema, previa autorización")
    cli = kicad_cli()
    version_result = run([cli, "version"], root) if cli else None
    version = version_result.stdout.strip() if version_result else ""
    major = version.split(".")[0]
    supported = bool(version_result and version_result.returncode == 0 and major.isdigit() and int(major) >= 9)
    detail = version if supported else (f"KiCad {version} instalado incompatible; se requiere 9+ (los archivos de KiCad 7-9 se leen igual)" if version
                                        else "KiCad CLI no detectado o incompatible")
    if version_result and version_result.returncode != 0:
        detail = "KiCad CLI falló al consultar su versión"
    check("kicad", "OK" if supported else "WARNING", detail,
          None if supported else "Instalar o actualizar KiCad con autorización")
    for name, spec in read_json(bootstrap.KIT / "kit.json")["tools"].items():
        python = venv_python(root, name)
        observed = None
        if python.is_file():
            result = run([python, "-c", "import importlib.metadata as m; print(m.version(" +
                          repr(spec["package"]) + "))"], root)
            if result.returncode == 0:
                observed = result.stdout.strip()
        ready = observed == spec["version"] and venv_entry(root, name, spec["entry"]).is_file()
        check("mcp:" + name, "OK" if ready else "WARNING",
              "Versión compatible instalada" if ready else "Falta versión compatible del MCP",
              None if ready else "Preparar entorno local " + name)
    for name in providers:
        if name in ("codex", "claude", "gemini"):
            check("client:" + name, "OK" if shutil.which(name) else "WARNING",
                  "CLI detectada" if shutil.which(name) else "CLI no detectada; puede existir extensión o cliente web")
    try:
        plan = bootstrap.make_plan(root, providers)
        report["fileChanges"] = sorted(plan.files)
        if plan.files:
            report["actions"].append("Crear o actualizar archivos administrados del producto")
            if report["mode"] == "existing":
                check("configurationSync", "WARNING",
                      "Hay archivos administrados pendientes de sincronizar",
                      "Revisar plan y ejecutar apply o repair")
    except (ValueError, OSError) as exc:
        check("configuration", "ERROR", str(exc))
    if any(item["status"] == "ERROR" for item in report["checks"]):
        report["status"] = "ERROR"
    elif any(item["status"] == "WARNING" for item in report["checks"]):
        report["status"] = "WARNING"
    return report


def main() -> int:
    utf8_io()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "plan", "apply", "repair", "verify"))
    parser.add_argument("--root", type=Path, required=True, help="Raíz explícita del producto, que contiene Kit-IA-PCB")
    parser.add_argument("--providers", default="all", help="Clientes a configurar; all para todos")
    args = parser.parse_args()
    try:
        providers = normalize_clients(args.providers)
        report = inspect(args.root, providers)
        if args.mode in ("check", "plan"):
            if args.mode == "check":
                report.pop("actions", None)
                report.pop("fileChanges", None)
            print(json_text(report))
            return 2 if report["status"] == "ERROR" else 0
        if report["status"] == "ERROR":
            print(json_text(report))
            return 2
        if args.mode in ("apply", "repair"):
            if not uv_executable():
                print("Falta uv. Instálalo desde su fuente oficial con autorización y repite el comando.", file=sys.stderr)
                return 2
            command = [sys.executable, str(bootstrap.KIT / "scripts/bootstrap.py"), "init",
                       "--root", str(args.root.resolve()), "--providers", args.providers, "--install"]
            if args.mode == "repair":
                command.append("--repair")
            result = subprocess.run(command,
                                    cwd=args.root.resolve())
            if result.returncode:
                return result.returncode
            report = inspect(args.root, providers)
        if args.mode == "verify" or args.mode in ("apply", "repair"):
            if report["mode"] == "existing" and report.get("fileChanges"):
                for item in report["checks"]:
                    if item["name"] == "configurationSync":
                        item["status"] = "ERROR"
                        item["detail"] = "La configuración local no coincide con el plan; revisar y reparar"
                        break
            if report["mode"] == "new":
                report["checks"].append({"name": "configuration", "status": "ERROR", "detail": "Proyecto sin iniciar"})
                report["status"] = "ERROR"
            else:
                smoke_file = args.root.resolve() / ".pcb-local/smoke.json"
                mcp_ready = all(item["status"] == "OK" for item in report["checks"]
                                if item["name"].startswith("mcp:"))
                if args.mode == "verify" and mcp_ready:
                    probe = run([venv_python(args.root.resolve(), "kicad"),
                                 bootstrap.KIT / "scripts/smoke.py", "--root", args.root.resolve()],
                                args.root.resolve(), timeout=180)
                    smoke_ok = probe.returncode == 0
                elif args.mode == "verify":
                    smoke_ok = False
                else:
                    smoke = read_json(smoke_file, {})
                    smoke_ok = bool(smoke.get("tools")) and all(
                        item.get("connected") and item.get("tools") for item in smoke["tools"].values())
                report["checks"].append({"name": "mcpSmoke", "status": "OK" if smoke_ok else "ERROR",
                                         "detail": "Descubrimiento MCP local correcto" if smoke_ok else
                                         "Ejecuta apply/repair y revisa los registros locales de smoke"})
                report["checks"].append({"name": "mcpConnection", "status": "NOT_APPLICABLE",
                                         "detail": "Abre o reinicia el cliente y revisa confianza del proyecto, aprobación de MCP y hooks"})
            if any(item["status"] == "ERROR" for item in report["checks"]):
                report["status"] = "ERROR"
            for item in report["checks"]:
                if item["name"] == "kicad" and item["status"] != "OK":
                    item["status"] = "ERROR"
                    report["status"] = "ERROR"
            report.pop("actions", None)
            print(json_text(report))
            return 2 if report["status"] == "ERROR" else 0
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"Instalación no completada: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
