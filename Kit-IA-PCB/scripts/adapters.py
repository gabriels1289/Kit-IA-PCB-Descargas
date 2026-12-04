"""Project-scoped adapters for Copilot, Cursor, OpenCode and Cascade."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import shlex
from common import json_text

BASE_CLIENTS = ("codex", "claude", "gemini")
EXTRA_CLIENTS = ("copilot", "cursor", "opencode", "windsurf")
CLIENTS = BASE_CLIENTS + EXTRA_CLIENTS


def ps_hook(python, script, root, provider, event):
    quote = lambda value: "'" + str(value).replace("'", "''") + "'"
    return "& " + " ".join(quote(v) for v in (
        python, script, "--root", root, "--provider", provider, "--event", event))


def normalize_clients(value):
    names = value.split(",") if isinstance(value, str) else list(value)
    aliases = {"github": "copilot", "github-copilot": "copilot", "vscode": "copilot"}
    names = [aliases.get(x.strip().lower(), x.strip().lower()) for x in names]
    if names == ["all"]:
        return list(CLIENTS)
    if not names or any(x not in CLIENTS for x in names):
        raise ValueError("Clientes válidos: all, " + ",".join(CLIENTS))
    return list(dict.fromkeys(names))


def flat_hooks(data, mapping):
    hooks = data.setdefault("hooks", {})
    for event, handler in mapping.items():
        existing = hooks.setdefault(event, [])
        hooks[event] = [x for x in existing if "scripts/hooks.py" not in
                        (x.get("command", "") + x.get("powershell", "")).replace("\\", "/")] + [handler]


def configure(plan, root, kit, relkit, provider, entries, policy, entry, python):
    # Lazy import keeps the installer helpers in one place.
    from bootstrap import hook_command, managed, merge_json, owned_entries
    skills = {"copilot": ".github/skills", "cursor": ".cursor/skills",
              "opencode": ".opencode/skills", "windsurf": ".windsurf/skills"}[provider]
    for src in (kit / "skills").rglob("*"):
        if src.is_file():
            plan.add(skills + "/" + src.relative_to(kit / "skills").as_posix(),
                     src.read_text(encoding="utf-8").replace("{{KIT}}", relkit))
    if provider == "copilot":
        instructions = ".github/copilot-instructions.md"
        plan.add(instructions, managed(plan.current(instructions), entry, markdown=True), shared=True)
        def vscode(d):
            servers = d.setdefault("servers", {})
            for name, server in entries.items():
                value = {**server, "type": "stdio"}
                if name in servers and servers[name] != value and ".vscode/mcp.json" not in plan.previous["files"]:
                    raise ValueError(f"Servidor VS Code ajeno: {name}")
                servers[name] = value
        merge_json(plan, ".vscode/mcp.json", vscode)
        copilot_entries = {k: {**v, "type": "local", "tools": ["*"]} for k, v in entries.items()}
        merge_json(plan, ".github/mcp.json",
                   lambda d: owned_entries(d, copilot_entries, plan.previous, ".github/mcp.json"))
        hooks = {}
        events = {"sessionStart": "SessionStart", "userPromptSubmitted": "UserPromptSubmit",
                  "subagentStart": "SubagentStart", "agentStop": "Stop", "sessionEnd": "SessionEnd"}
        for native, event in events.items():
            portable = ["python3", f"{relkit}/scripts/hooks.py", "--root", ".", "--provider", provider, "--event", event]
            # Copilot format is also consumed by VS Code Local; commands run synchronously.
            command = shlex.join(["python", f"{relkit}/scripts/hooks.py", "--root", ".",
                                  "--provider", provider, "--event", event])
            hooks[native] = [{"type": "command", "bash": shlex.join(portable),
                             "powershell": command, "timeoutSec": 300 if event != "SessionEnd" else 3}]
        plan.add(".github/hooks/pcb-kit.json", json_text({"version": 1, "hooks": hooks}))
    elif provider == "cursor":
        merge_json(plan, ".cursor/mcp.json",
                   lambda d: owned_entries(d, entries, plan.previous, ".cursor/mcp.json"))
        rule = "---\ndescription: Diseño electrónico, preflight y continuidad del kit PCB\nalwaysApply: true\n---\n" + entry
        plan.add(".cursor/rules/pcb-kit.mdc", rule)
        def cursor(d):
            d.setdefault("version", 1)
            mapping = {}
            for event in ("sessionStart", "beforeSubmitPrompt", "subagentStart", "stop", "sessionEnd"):
                mapping[event] = {"command": hook_command(python, kit / "scripts/hooks.py", root, provider, event),
                                  "timeout": 300 if event != "sessionEnd" else 3}
            flat_hooks(d, mapping)
        merge_json(plan, ".cursor/hooks.json", cursor)
    elif provider == "opencode":
        def opencode(d):
            if not isinstance(d.setdefault("mcp", {}), dict):
                raise ValueError("opencode.json: mcp debe ser un objeto.")
            for name, server in entries.items():
                value = {"type": "local", "command": [server["command"], *server["args"]],
                         "environment": server["env"], "enabled": True}
                if name in d["mcp"] and d["mcp"][name] != value and "opencode.json" not in plan.previous["files"]:
                    raise ValueError(f"Servidor OpenCode ajeno: {name}")
                d["mcp"][name] = value
            d.setdefault("$schema", "https://opencode.ai/config.json")
        merge_json(plan, "opencode.json", opencode)
        command = [str(python), str(kit / "scripts/preflight.py"), "--root", str(root), "--provider", provider]
        plugin = (
            'import { spawnSync } from "node:child_process";\n'
            'export const PcbPreflightPlugin = async (ctx) => {\n'
            '  const refresh = async () => {\n'
            '    const cmd = ' + json.dumps(command) + ';\n'
            '    const result = spawnSync(cmd[0], cmd.slice(1), {cwd: ' + json.dumps(str(root)) +
            ', encoding: "utf8", timeout: 270000, windowsHide: true});\n'
            '    if (result.error) throw result.error;\n'
            '    // Failed refresh is recorded for the agent; it must use direct sources.\n'
            '    if (result.status !== 0) console.error("PCB preflight: " + result.stderr);\n'
            '  };\n'
            '  if (typeof ctx.session?.hook === "function") {\n'
            '    await ctx.session.hook("prompt", refresh);\n'
            '    return {};\n'
            '  }\n'
            '  return {"chat.message": refresh};\n'
            '};\n'
        )
        plan.add(".opencode/plugins/pcb-preflight.js", plugin)
    else:
        rule = "---\ntrigger: always_on\n---\n" + entry
        plan.add(".windsurf/rules/pcb-kit.md", rule)
        def cascade(d):
            flat_hooks(d, {"pre_user_prompt": {
                "command": hook_command(python, kit / "scripts/hooks.py", root, provider, "pre_user_prompt"),
                "powershell": ps_hook(python, kit / "scripts/hooks.py", root, provider, "pre_user_prompt"),
                "show_output": False}})
        merge_json(plan, ".windsurf/hooks.json", cascade)
        # Cascade has user-scoped MCP config; do not pretend it reads a workspace file.
        # Reduce the 109-tool KiCad surface to stay below Cascade's 100-tool limit.
        disabled = ["list_lib_symbols", "get_symbol_info", "add_symbol", "export_symbol_svg",
                    "upgrade_symbol_lib", "list_lib_footprints", "get_footprint_info",
                    "export_footprint_svg", "upgrade_footprint_lib", "create_symbol_library",
                    "create_sym_lib_table", "add_hierarchical_sheet", "remove_hierarchical_sheet",
                    "modify_hierarchical_sheet", "add_sheet_pin", "remove_sheet_pin",
                    "validate_hierarchy", "is_root_schematic", "list_hierarchy", "get_sheet_info",
                    "trace_hierarchical_net", "list_cross_sheet_nets", "get_symbol_instances",
                    "move_hierarchical_sheet", "reorder_sheet_pages", "duplicate_sheet",
                    "flatten_hierarchy", "export_hierarchical_netlist", "run_jobset"]
        values = copy.deepcopy(entries)
        values["pcb-kicad"]["disabledTools"] = disabled
        plan.add(".pcb-kit/adapters/windsurf-mcp.json", json_text({"mcpServers": values}))
    for role, spec in policy["roles"].items():
        settings = spec.get(provider, {"model": "inherit", "effort": "client-default"})
        name = "pcb-" + role
        body = f"---\nname: {name}\ndescription: {json.dumps(spec['description'], ensure_ascii=False)}\n"
        if provider == "copilot":
            if settings["model"] != "inherit":
                body += f"model: {json.dumps(settings['model'])}\n"
            body += "tools: [read, search]\n"
            path = f".github/agents/{name}.agent.md"
        elif provider == "cursor":
            body += f"model: {settings['model']}\nreadonly: true\n"
            path = f".cursor/agents/{name}.md"
        elif provider == "opencode":
            body += "mode: subagent\ntools:\n  write: false\n  edit: false\n  bash: false\n"
            if settings["model"] != "inherit":
                body += f"model: {settings['model']}\n"
            path = f".opencode/agents/{name}.md"
        else:
            # Cascade does not expose this custom-agent format; these are role guides.
            path = f".pcb-kit/roles/{provider}/{name}.md"
        body += ("---\n" + spec["description"] + "\n"
                 f"Lee {relkit}/rules/entry.md y {relkit}/rules/orchestration.md. "
                 "Antes de empezar pide al coordinador el preflight y verifica su resultado. "
                 "Sólo lectura; no delegues ni cambies archivos. Devuelve fuentes, hallazgos, "
                 "evidencia y límites. El coordinador registra/aplica el resultado.\n")
        plan.add(path, body)
