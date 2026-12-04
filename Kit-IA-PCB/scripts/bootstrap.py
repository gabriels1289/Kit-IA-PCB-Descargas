"""Non-destructive, project-scoped installer for the three coding clients."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import platform
import tarfile
import tomllib
import urllib.request
import zipfile
from common import (atomic, digest, identity, inside, json_text, kicad_cli, now,
                    project, read_json, run, stamp, utf8_io, venv_entry, venv_python)
from common import uv_executable
from adapters import BASE_CLIENTS, CLIENTS, configure, normalize_clients
import uames_install

KIT = Path(__file__).resolve().parents[1]
BEGIN, END = "# BEGIN KIT-IA-PCB", "# END KIT-IA-PCB"


def managed(text, content, markdown=False):
    a, b = ("<!-- BEGIN KIT-IA-PCB -->", "<!-- END KIT-IA-PCB -->") if markdown else (BEGIN, END)
    if text.count(a) != text.count(b) or text.count(a) > 1:
        raise ValueError("Bloque administrado incompleto o duplicado; conserva el archivo y revísalo.")
    block = a + "\n" + content.rstrip() + "\n" + b
    if a in text:
        return re.sub(re.escape(a) + r".*?" + re.escape(b), lambda _: block, text, flags=re.S)
    return text.rstrip() + ("\n\n" if text.strip() else "") + block + "\n"


class Plan:
    def __init__(self, root):
        self.root, self.files = Path(root).resolve(), {}
        inside(self.root, ".pcb-local")
        self.inputs = {}
        previous = self.current(".pcb-local/install-manifest.json")
        self.previous = json.loads(previous) if previous else {"files": {}}

    def remember(self, rel, value):
        if rel in self.inputs and self.inputs[rel] != value:
            raise ValueError(f"{rel} cambió mientras se preparaba el plan. Repite el plan.")
        self.inputs[rel] = value

    def current(self, rel):
        path = inside(self.root, rel)
        raw = path.read_bytes() if path.exists() else None
        self.remember(rel, hashlib.sha256(raw).hexdigest() if raw is not None else None)
        return raw.decode("utf-8-sig") if raw is not None else ""

    def unchanged(self, rel):
        path = inside(self.root, rel)
        actual = digest(path) if path.exists() else None
        if actual != self.inputs[rel]:
            raise ValueError(f"{rel} cambió desde el plan. Conservado; repite el plan antes de aplicar.")

    def add(self, rel, content, shared=False, preserve=False):
        path = inside(self.root, rel)
        if preserve and path.exists():
            return
        current = self.current(rel)
        exists = self.inputs[rel] is not None
        tracked = self.previous["files"].get(rel)
        if exists and current != content and not shared:
            if not tracked or self.inputs[rel] != tracked["after"]:
                raise ValueError(f"Archivo ajeno o editado: {rel}. No se sobrescribió.")
        if not exists or current != content:
            self.files[rel] = content

    def apply(self):
        lock = inside(self.root, ".pcb-local/install.lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise ValueError("Otra configuración está aplicándose; revisa .pcb-local/install.lock antes de continuar.") from exc
        os.close(fd)
        try:
            self._apply_locked()
        finally:
            lock.unlink()

    def _apply_locked(self):
        self.unchanged(".pcb-local/install-manifest.json")
        for rel in self.files:
            self.unchanged(rel)
        baseline = copy.deepcopy(self.previous)
        prepared = {}
        backup_root = f".pcb-local/backups/{stamp()}"
        for rel, content in self.files.items():
            path = inside(self.root, rel)
            entry = copy.deepcopy(baseline["files"].get(rel, {}))
            if rel not in baseline["files"]:
                entry["before"] = None
                if path.exists():
                    saved = inside(self.root, backup_root + "/" + rel)
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, saved)
                    entry["before"] = saved.relative_to(self.root).as_posix()
            entry["after"] = hashlib.sha256(content.encode("utf-8")).hexdigest()
            prepared[rel] = entry
        for rel in self.files:
            self.unchanged(rel)
        for rel, content in self.files.items():
            self.unchanged(".pcb-local/install-manifest.json")
            self.unchanged(rel)
            atomic(inside(self.root, rel), content)
            baseline["files"][rel] = prepared[rel]
            self._save_manifest(baseline)
        if not self.files:
            self._save_manifest(baseline)

    def _save_manifest(self, baseline):
        self.unchanged(".pcb-local/install-manifest.json")
        baseline.update(schemaVersion=1, kitVersion=read_json(KIT / "kit.json")["version"], updatedAt=now())
        text = json_text(baseline)
        atomic(self.root / ".pcb-local/install-manifest.json", text)
        self.inputs[".pcb-local/install-manifest.json"] = hashlib.sha256(text.encode("utf-8")).hexdigest()


def merge_json(plan, rel, change):
    text = plan.current(rel)
    data = json.loads(text) if text else {}
    if not isinstance(data, dict):
        raise ValueError(f"Se esperaba objeto JSON: {rel}")
    change(data)
    plan.add(rel, json_text(data), shared=True)


def owned_entries(data, entries, previous, rel):
    servers = data.setdefault("mcpServers", {})
    for key, value in entries.items():
        if key in servers and servers[key] != value and rel not in previous["files"]:
            raise ValueError(f"MCP existente con nombre reservado {key} en {rel}; no se reemplazó.")
        servers[key] = value


def hook_command(python, script, root, provider, event):
    if Path(script).is_relative_to(root):
        # Los archivos de hooks se versionan: sin rutas de esta máquina.
        rel = Path(script).relative_to(root).as_posix()
        head = (f'python "$CLAUDE_PROJECT_DIR/{rel}" --root "$CLAUDE_PROJECT_DIR"' if provider == "claude"
                else f"python {shlex.quote(rel)} --root .")
        return f"{head} --provider {provider} --event {event}"
    args = [str(python), str(script), "--root", str(root), "--provider", provider, "--event", event]
    if os.name == "nt":
        quote = lambda s: "'" + s.replace("'", "''") + "'"
        inner = "& " + " ".join(quote(x) for x in args)
        return "powershell.exe -NoProfile -NonInteractive -Command " + subprocess.list2cmdline([inner])
    return shlex.join(args)


def merge_hooks(data, events):
    hooks = data.setdefault("hooks", {})
    for name, group in events.items():
        groups = hooks.setdefault(name, [])
        cleaned = []
        for old in groups:
            keep = [h for h in old.get("hooks", []) if
                    "pcb-kit-hook" not in h.get("command", "") and
                    "scripts/hooks.py" not in h.get("command", "").replace("\\", "/")]
            if keep:
                cleaned.append({**old, "hooks": keep})
        hooks[name] = cleaned + [group]


def make_plan(root, providers):
    providers = normalize_clients(providers)
    root = root.resolve()
    if not KIT.is_relative_to(root):
        raise ValueError("Copia Kit-IA-PCB dentro de la carpeta del proyecto antes de iniciar.")
    relkit = KIT.relative_to(root).as_posix() or "."
    existing = read_json(root / ".pcb-kit/project.json", {})
    if existing and existing.get("kitPath") != relkit:
        raise ValueError("Este proyecto ya tiene otro kit. Revisa .pcb-kit/project.json.")
    plan = Plan(root)
    manifest = read_json(KIT / "kit.json")
    py = Path(sys.executable).resolve()
    boot = f'python "{relkit}/scripts/bootstrap.py"'
    cfg = {**existing, "schemaVersion": 1, "kitVersion": manifest["version"],
           "cad": existing.get("cad", "kicad"),
           "kitPath": relkit, "providers": sorted(set(providers) | set(existing.get("providers", []))),
           "createdAt": existing.get("createdAt", now())}
    plan.add(".pcb-kit/project.json", json_text(cfg), shared=True)
    for src in (KIT / "templates/project").rglob("*"):
        if src.is_file():
            rel = src.relative_to(KIT / "templates/project").as_posix()
            content = src.read_text(encoding="utf-8").replace("{{KIT}}", relkit)
            plan.add(rel, content, preserve=True)
    entry = (
        "## Kit de diseño electrónico\n\n"
        f"Al recibir «inicia», «configura» o un pedido de PCB, lee {relkit}/rules/entry.md.\n"
        f"Si falta .pcb-kit/project.json, ejecuta {boot} init --root . --install "
        "o el iniciador PowerShell; continúa con la entrevista del producto.\n"
        "En cada petición lee docs/planning/PROGRESS.md y docs/project/requirements.json.\n"
        f"Antes de analizar CADA prompt, ejecuta python {relkit}/scripts/preflight.py --root . "
        "y espera el resultado. Si ya lo ejecutó un hook, verifica .pcb-local/preflight.json "
        "y la vigencia con context.py status. Si falla, usa fuentes directas, nunca índices viejos.\n"
        f"Selecciona las skills pcb-* instaladas; si no están disponibles, lee {relkit}/skills/ "
        "y sólo la skill pertinente. Aplica la política común al cliente activo.\n"
        "Antes de cerrar registra decisiones, resultados, evidencia y siguiente acción. "
        f"Para tareas relevantes consulta python {relkit}/scripts/uames.py --root . retrieve "
        "con --domain y --signal de la tarea; sigue rules/memory.md del kit. "
        "La memoria es información, no autoridad. Captura sólo aprendizajes duraderos con evidencia; "
        "No confundas instalación, diseño comprobado y producto probado."
    )
    for name in ["AGENTS.md", "CLAUDE.md", "GEMINI.md"]:
        plan.add(name, managed(plan.current(name), entry, markdown=True), shared=True)
    ignores = (KIT / "templates/gitignore.txt").read_text(encoding="utf-8").replace("{{KIT}}", relkit)
    plan.add(".gitignore", managed(plan.current(".gitignore"), ignores), shared=True)
    for name in [".graphifyignore", ".code-review-graphignore"]:
        plan.add(name, managed(plan.current(name), ignores), shared=True)
    plan.add(".gitattributes", managed(plan.current(".gitattributes"),
        "*.py text eol=lf\n*.md text eol=lf\n*.json text eol=lf\n*.toml text eol=lf\n*.sh text eol=lf\n*.cmd text eol=crlf"), shared=True)
    entries = {}
    for name, spec in manifest["tools"].items():
        command = venv_entry(root, name, spec["entry"])
        args = {"kicad": [], "crg": ["serve", "--repo", str(root), "--tools",
                "get_minimal_context_tool,detect_changes_tool,get_review_context_tool,query_graph_tool,"
                "get_impact_radius_tool,list_graph_stats_tool,traverse_graph_tool"],
                "graphify": [str(root / "graphify-out/graph.json")]}[name]
        entries[f"pcb-{name}"] = {"command": str(command), "args": args, "cwd": str(root),
            "env": {"PYTHONUTF8": "1", "GRAPHIFY_QUERY_LOG_DISABLE": "1",
                    "GRAPHIFY_GOOGLE_WORKSPACE": "0", "GRAPHIFY_NO_TIPS": "1"}}
        if name == "kicad" and kicad_cli():
            entries[f"pcb-{name}"]["env"]["PATH"] = str(kicad_cli().parent) + os.pathsep + os.environ.get("PATH", "")
        if name == "kicad" and router_env(root):
            env = entries[f"pcb-{name}"]["env"]
            extra = router_env(root)
            env["PATH"] = extra["PATH"].split(os.pathsep)[0] + os.pathsep + env.get("PATH", os.environ.get("PATH", ""))
            env.update({k: v for k, v in extra.items() if k != "PATH"})
    policy = read_json(root / ".pcb-kit/models.json", read_json(KIT / "integrations/models.json"))
    defaults = read_json(KIT / "integrations/models.json")
    for role, spec in defaults["roles"].items():
        policy["roles"].setdefault(role, copy.deepcopy(spec))
    for role, spec in policy["roles"].items():
        for provider in providers:
            spec.setdefault(provider, defaults["roles"][role].get(provider,
                            {"model": "inherit", "effort": "client-default"}))
    plan.add(".pcb-kit/models.json", json_text(policy), shared=True)
    plan.add(".pcb-kit/adapters/portable-mcp.json", json_text({"mcpServers": entries}))
    for provider in providers:
        if provider not in BASE_CLIENTS:
            configure(plan, root, KIT, relkit, provider, entries, policy, entry, py)
            continue
        skillroot = {"codex": ".agents/skills", "claude": ".claude/skills",
                     "gemini": ".gemini/skills"}[provider]
        for source in (KIT / "skills").rglob("*"):
            if source.is_file():
                rel = f"{skillroot}/{source.relative_to(KIT / 'skills').as_posix()}"
                plan.add(rel, source.read_text(encoding="utf-8").replace("{{KIT}}", relkit))
        hooks = {}
        mapping = {"codex": ["SessionStart", "UserPromptSubmit", "SubagentStart", "PreCompact", "Stop", "SessionEnd"],
                   "claude": ["SessionStart", "UserPromptSubmit", "SubagentStart", "PreCompact", "Stop", "SessionEnd"],
                   "gemini": ["SessionStart", "BeforeAgent", "PreCompress", "AfterAgent", "SessionEnd"]}
        for event in mapping[provider]:
            command = hook_command(py, KIT / "scripts/hooks.py", root, provider, event)
            timeout = (300000 if provider == "gemini" else 300) if event in (
                "UserPromptSubmit", "BeforeAgent", "SubagentStart") else (
                2000 if provider == "gemini" else (3 if event == "SessionEnd" else 10))
            handler = {"type": "command", "command": command, "timeout": timeout}
            if provider == "gemini":
                handler["name"] = "pcb-kit-hook"
            if provider == "codex" and event in ("SessionStart", "UserPromptSubmit"):
                handler["additionalContextLimit"] = 1000
            hooks[event] = {"hooks": [handler]}
        if provider == "claude":
            merge_json(plan, ".mcp.json", lambda d: owned_entries(d, entries, plan.previous, ".mcp.json"))
            merge_json(plan, ".claude/settings.json", lambda d: merge_hooks(d, hooks))
        elif provider == "gemini":
            def gemini(d):
                owned_entries(d, entries, plan.previous, ".gemini/settings.json")
                merge_hooks(d, hooks)
                d.setdefault("experimental", {}).setdefault("enableAgents", True)
                model_configs = d.setdefault("modelConfigs", {})
                scopes = {"pcb-" + role for role in policy["roles"]}
                overrides = model_configs.setdefault("overrides", [])
                retained = [o for o in overrides if o.get("match", {}).get("overrideScope") not in scopes]
                if len(retained) != len(overrides) and ".gemini/settings.json" not in plan.previous["files"]:
                    raise ValueError("Gemini ya tiene overrides para los roles reservados pcb-*.")
                model_configs["overrides"] = retained
                for role, spec in policy["roles"].items():
                    settings = spec["gemini"]
                    if settings.get("effort") == "native-default":
                        continue
                    model_configs["overrides"].append({"match": {"overrideScope": "pcb-" + role},
                        "modelConfig": {"generateContentConfig": {
                            "thinkingConfig": {"thinkingLevel": settings["effort"]}}}})
            merge_json(plan, ".gemini/settings.json", gemini)
        else:
            original = plan.current(".codex/config.toml")
            parsed = tomllib.loads(original)
            if "hooks" in parsed:
                raise ValueError("Codex ya tiene hooks inline: integra manualmente para no ejecutarlos dos veces.")
            unowned = original.split(BEGIN)[0]
            for name in entries:
                if name in tomllib.loads(unowned).get("mcp_servers", {}):
                    raise ValueError(f"Servidor Codex ajeno con nombre {name}.")
            sections = []
            for name, server in entries.items():
                sections += [f"[mcp_servers.{name}]", f"command = {json.dumps(server['command'])}",
                             f"args = {json.dumps(server['args'])}", f"cwd = {json.dumps(str(root))}",
                             "startup_timeout_sec = 60", "tool_timeout_sec = 120",
                             f"[mcp_servers.{name}.env]"]
                sections += [f"{k} = {json.dumps(v)}" for k, v in server["env"].items()]
            if "agents" not in tomllib.loads(unowned):
                sections += ["[agents]", "max_threads = 3", "max_depth = 1"]
            for role in policy["roles"]:
                name = "pcb-" + role
                if name in tomllib.loads(unowned).get("agents", {}):
                    raise ValueError(f"Agente Codex ajeno con nombre {name}.")
                sections += [f"[agents.{name}]", f"description = {json.dumps(policy['roles'][role]['description'], ensure_ascii=False)}",
                             f'config_file = "agents/{name}.toml"']
            content = managed(original, "\n".join(sections))
            tomllib.loads(content)
            plan.add(".codex/config.toml", content, shared=True)
            merge_json(plan, ".codex/hooks.json", lambda d: merge_hooks(d, hooks))
        for role, spec in policy["roles"].items():
            name = "pcb-" + role
            instructions = (
                f"Lee {relkit}/rules/entry.md y {relkit}/rules/orchestration.md. "
                f"Tu rol es {spec['description']} Preflight: verifica Git, las fuentes y contexto vigente. "
                "Eres lector: no edites ni ejecutes herramientas que escriben. Devuelve hallazgos con "
                "archivo, evidencia, gravedad y sugerencia. No delegues. El coordinador aplica cambios. "
                "Cita datasheets y separa inferencias de mediciones." + (" " + spec["extra"] if spec.get("extra") else "")
            )
            model = spec[provider]["model"]
            if provider == "codex":
                body = f"name = {json.dumps(name)}\ndescription = {json.dumps(spec['description'], ensure_ascii=False)}\n"
                if model != "inherit":
                    body += f"model = {json.dumps(model)}\nmodel_reasoning_effort = {json.dumps(spec[provider]['effort'])}\n"
                body += 'sandbox_mode = "read-only"\ndeveloper_instructions = ' + json.dumps(instructions, ensure_ascii=False) + "\n"
                tomllib.loads(body)
                plan.add(f".codex/agents/{name}.toml", body)
            else:
                if provider == "claude":
                    name = spec[provider].get("agentName", name)
                    own = f".claude/agents/{name}.md"
                    if name != "pcb-" + role and (root / own).exists() and own not in plan.previous["files"]:
                        continue  # no pisar un agente propio con el mismo nombre
                body = f"---\nname: {name}\ndescription: {json.dumps(spec['description'], ensure_ascii=False)}\nmodel: {model}\n"
                if provider == "claude":
                    body += f"tools: {spec[provider].get('tools', 'Read, Glob, Grep')}\nmaxTurns: {spec['maxTurns']}\neffort: {spec[provider]['effort']}\n"
                else:
                    body += f"kind: local\ntools:\n  - read_file\n  - list_directory\n  - glob\n  - grep_search\nmax_turns: {spec['maxTurns']}\ntimeout_mins: 10\n"
                body += "---\n" + instructions + "\n"
                plan.add(f".{provider}/agents/{name}.md", body)
    # UAMES va después de los hooks del kit: mismos archivos, comandos relativos y versionables.
    for provider in providers:
        config = uames_install.client_config(provider, f"{relkit}/scripts")
        if config:
            rel, change = config
            text = plan.files.get(rel) or plan.current(rel)
            data = json.loads(text) if text.strip() else {}
            change(data)
            plan.files.pop(rel, None)
            plan.add(rel, json_text(data), shared=True)
    return plan


def install_tools(root, force=False):
    uv = uv_executable()
    if not uv:
        raise ValueError("Falta uv. En Windows ejecuta iniciar.ps1 -InstallSystem.")
    logs = root / ".pcb-local/install-logs"
    logs.mkdir(parents=True, exist_ok=True)
    for name, spec in read_json(KIT / "kit.json")["tools"].items():
        python = venv_python(root, name)
        if python.exists() and not force:
            installed = run([python, "-c", "import importlib.metadata as m; print(m.version(" +
                             repr(spec["package"]) + "))"], root)
            if installed.returncode == 0 and installed.stdout.strip() == spec["version"] and \
                    venv_entry(root, name, spec["entry"]).exists():
                print(f"{name}: versión compatible ya disponible.", flush=True)
                continue
        label = {"kicad": "diseño de placas", "crg": "consulta del código",
                 "graphify": "consulta de documentación"}.get(name, name)
        print(f"Preparando herramientas de {label}. Espera a que termine; los detalles quedan en los registros locales.", flush=True)
        if not python.exists():
            result = run([uv, "venv", "--python", "3.11", str(python.parent.parent)], root, timeout=240)
            if result.returncode:
                raise ValueError(result.stderr[-1500:])
        lock = KIT / f"integrations/requirements/{name}.lock"
        result = run([uv, "pip", "sync", "--python", python, "--require-hashes", lock], root, timeout=600)
        atomic(logs / f"{name}.log", result.stdout + result.stderr)
        if result.returncode:
            raise ValueError(f"No se pudo preparar {name}. Consulta README.html, 'Si algo no sale como esperabas'. "
                             f"Detalle para pedir ayuda: {logs / (name + '.log')}")


def router_dir(root):
    return root / ".pcb-local/tools/router"


def router_platform():
    system = {"win32": "windows", "linux": "linux", "darwin": "mac"}.get(sys.platform)
    machine = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine().lower())
    return f"{system}-{machine}"


def router_java(root):
    candidates = list((router_dir(root) / "jre").glob("*/bin/java*")) + list((router_dir(root) / "jre").glob("*/Contents/Home/bin/java"))
    return next((x for x in candidates if x.stem == "java" and x.suffix in ("", ".exe") and x.is_file()), None)


def router_env(root):
    """PATH and jar the autorouter tool needs; empty when the optional router is not installed."""
    java, jar = router_java(root), router_dir(root) / "freerouting.jar"
    if not java or not jar.is_file():
        return {}
    return {"PATH": str(java.parent) + os.pathsep + os.environ.get("PATH", ""), "FREEROUTING_JAR": str(jar),
            "JAVA_HOME": str(java.parent.parent)}


def fetch_verified(url, expected, destination):
    """Download to a temporary file and keep it only when its SHA-256 matches the pinned value."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as output:
        shutil.copyfileobj(response, output)
    if hashlib.sha256(partial.read_bytes()).hexdigest() != expected:
        partial.unlink()
        raise ValueError(f"La descarga de {url} no coincide con la suma de verificación fijada.")
    os.replace(partial, destination)


def extract_archive(archive, target):
    target.mkdir(parents=True, exist_ok=True)
    base = target.resolve()
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as bundle:
            for name in bundle.namelist():
                if not (base / name).resolve().is_relative_to(base):
                    raise ValueError("El archivo descargado contiene rutas fuera de la carpeta destino.")
            bundle.extractall(target)
    else:
        with tarfile.open(archive) as bundle:
            bundle.extractall(target, filter="data")


def install_router(root, force=False):
    """Pinned Java and Freerouting under .pcb-local/tools/router, used by the MCP autoroute_pcb tool."""
    spec = read_json(KIT / "kit.json").get("router")
    if not spec:
        return False
    jar = router_dir(root) / "freerouting.jar"
    if not force and router_java(root) and jar.is_file() and digest(jar) == spec["freerouting"]["sha256"]:
        print("autoruteo: Java y Freerouting ya disponibles.", flush=True)
        return True
    jre = spec["jre"].get(router_platform())
    if not jre:
        print(f"autoruteo: no hay Java fijado para {router_platform()}; el ruteo será manual.", flush=True)
        return False
    print("Preparando el autoruteo (Java 25 y Freerouting). Es una descarga grande, con verificación de suma.", flush=True)
    work = router_dir(root)
    archive = work / ("jre-download" + (".zip" if jre["url"].endswith(".zip") else ".tar.gz"))
    fetch_verified(jre["url"], jre["sha256"], archive)
    shutil.rmtree(work / "jre", ignore_errors=True)
    extract_archive(archive, work / "jre")
    archive.unlink()
    fetch_verified(spec["freerouting"]["url"], spec["freerouting"]["sha256"], jar)
    return True


def doctor(root):
    root, kit, config = project(root)
    tools = {}
    for name, spec in read_json(kit / "kit.json")["tools"].items():
        python = venv_python(root, name)
        state = {"installed": False, "expectedVersion": spec["version"]}
        if python.exists():
            result = run([python, "-c", "import importlib.metadata as m; print(m.version(" +
                          repr(spec["package"]) + "))"], root)
            state.update(installed=result.returncode == 0 and result.stdout.strip() == spec["version"],
                         observedVersion=result.stdout.strip())
        tools[name] = state
    cli = kicad_cli()
    version = run([cli, "version"], root).stdout.strip() if cli else None
    supported = bool(version and version.split(".")[0].isdigit() and int(version.split(".")[0]) >= 9)
    result = {"schemaVersion": 1, "root": str(root), "kit": config["kitVersion"],
              "kicadCli": str(cli) if cli else None, "kicadVersion": version, "kicadSupported": supported, "tools": tools,
              "router": {"java": str(router_java(root)) if router_java(root) else None,
                         "freerouting": (router_dir(root) / "freerouting.jar").is_file()},
              "clients": {x: shutil.which(x) for x in CLIENTS},
              "configuredClients": config.get("providers", []),
              "adapterNotes": {"windsurf": "Import .pcb-kit/adapters/windsurf-mcp.json at user scope",
                               "opencode": "Verify plugin API compatibility in the installed version",
                               "copilot": "Includes VS Code and CLI; cloud requires its own environment"},
              "clientConnection": "not-verified; run smoke and inspect each client's MCP panel",
              "hookTrust": "review /hooks in Codex; workspace trust and restart may be required",
              "git": identity(root)}
    print(json_text(result))
    return 0 if supported and all(x["installed"] for x in tools.values()) else 2


def restore(root, execute=False):
    manifest = read_json(root / ".pcb-local/install-manifest.json")
    if not manifest:
        raise ValueError("No hay instalación registrada.")
    for rel, entry in manifest["files"].items():
        path = inside(root, rel)
        if not path.exists() or digest(path) != entry["after"]:
            raise ValueError(f"{rel} cambió después de instalar. Conservado; restaura selectivamente.")
    print(json_text({"restore": list(manifest["files"]), "execute": execute}))
    if execute:
        for rel, entry in manifest["files"].items():
            path = inside(root, rel)
            if entry["before"]:
                shutil.copy2(inside(root, entry["before"]), path)
            else:
                path.unlink()
        (root / ".pcb-local/install-manifest.json").unlink()


def main():
    utf8_io()
    parser = argparse.ArgumentParser(description="Kit IA PCB: configuración local y recuperable")
    sub = parser.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init")
    init.add_argument("--root", type=Path, default=Path.cwd())
    init.add_argument("--providers", default="all")
    init.add_argument("--dry-run", action="store_true")
    init.add_argument("--install", action="store_true")
    init.add_argument("--repair", action="store_true", help="Resincroniza entornos MCP locales")
    init.add_argument("--git", action="store_true")
    for name in ["doctor", "restore"]:
        p = sub.add_parser(name)
        p.add_argument("--root", type=Path, default=Path.cwd())
        if name == "restore":
            p.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.cmd == "doctor":
            return doctor(root)
        if args.cmd == "restore":
            restore(root, args.execute)
            return 0
        providers = normalize_clients(args.providers)
        if not root.is_dir():
            raise ValueError("Crea primero la carpeta del proyecto.")
        if args.install and not args.dry_run:
            try:
                install_router(root, force=args.repair)
            except (OSError, ValueError) as error:
                print(f"autoruteo: no se pudo preparar ({error}). El ruteo será manual hasta repetir con --repair.", flush=True)
        plan = make_plan(root, providers)
        if args.dry_run or not sys.stdout.isatty():
            print(json_text({"project": str(root), "files": list(plan.files), "dryRun": args.dry_run,
                             "install": args.install, "gitInit": args.git}))
        else:
            print(f"Preparando {len(plan.files)} archivos de configuración para tu producto.", flush=True)
        if args.dry_run:
            return 0
        if args.install:
            install_tools(root, force=args.repair)
        plan.apply()
        uames_install.git_hook(root, KIT.relative_to(root).as_posix() + "/scripts")
        if args.git and not (root / ".git").exists():
            if not shutil.which("git"):
                raise ValueError("Git no está instalado. Los archivos del proyecto ya están creados.")
            result = run(["git", "init", "-b", "main"], root)
            if result.returncode:
                raise ValueError(result.stderr)
        if args.install:
            print("Comprobando las herramientas locales. Esto no verifica el acceso a tu cuenta de IA.", flush=True)
            result = run([sys.executable, KIT / "scripts/context.py", "preflight", "--root", root],
                         root, timeout=600)
            atomic(root / ".pcb-local/context-initial.log", result.stdout + result.stderr)
            if result.returncode:
                raise ValueError("Los archivos quedaron preparados, pero falta completar la preparación del contexto. "
                                 "Consulta README.html, 'Si algo no sale como esperabas'. "
                                 "Detalle para pedir ayuda: .pcb-local/context-initial.log")
            result = run([venv_python(root, "kicad"), KIT / "scripts/smoke.py", "--root", root],
                         root, timeout=180)
            atomic(root / ".pcb-local/smoke-initial.log", result.stdout + result.stderr)
            if result.returncode:
                raise ValueError("Los archivos quedaron preparados, pero falló la comprobación de herramientas locales. "
                                 "Consulta README.html, 'Si algo no sale como esperabas'. "
                                 "Detalle para pedir ayuda: .pcb-local/smoke-initial.log")
        print("Proyecto preparado. Abre tu aplicación de IA desde la carpeta del producto y describe qué quieres construir. "
              "Si ya estaba abierta, reiníciala. INICIAR puede ofrecerte abrirla en el siguiente paso.")
        return 0
    except (ValueError, OSError, tomllib.TOMLDecodeError, subprocess.TimeoutExpired) as exc:
        print(f"No se completó la configuración: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
