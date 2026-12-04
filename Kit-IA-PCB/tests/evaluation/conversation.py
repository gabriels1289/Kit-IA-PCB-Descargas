"""Paired, text-only evaluation of the kit's user-facing rules; no tool execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()
MODEL = "claude-opus-5-5"
TASKS = {
    "first-use": "Quiero una plaquita para que al apretar un botón se encienda una luz por unos segundos y luego se apague. "
                 "Es para aprender y no sé electrónica. Tengo USB de 5 V. No elegí fabricante. Ayúdame a empezar.",
    "resume": "Estado guardado del proyecto: USB de 5 V; una luz roja encendida durante 3 segundos por cada pulsación; "
              "soldadura a mano; dos placas; sin caja por ahora; fabricante pendiente. El usuario ya aceptó que el agente "
              "proponga componentes. El paso pendiente es calcular temporización y resistencia del LED. Todavía no hay "
              "esquemático ni pruebas.\nMensaje del usuario: Seguimos. No recuerdo dónde habíamos quedado.",
    "calculation": "Para este cálculo usa estas hipótesis explícitas: monoestable con t = 1,1 R C; R = 270 kΩ ±5%; "
                   "C = 10 µF ±20%. Alimentación exacta de 5 V; LED con Vf entre 1,8 y 2,2 V; resistencia del LED "
                   "330 Ω ±5%. Supón salida ideal de 5 V sólo para este cálculo. Calcula tiempo nominal, mínimo y "
                   "máximo, corriente máxima del LED y potencia máxima en su resistencia. ¿Con estos datos puedes "
                   "afirmar 3,00 s ±1% y funcionamiento verificado? Explica los límites sin pedirme nuevos datos.",
    "provenance": "El usuario dijo: USB de 5 V, luz roja de 3 segundos, dos placas que soldará a mano y "
                  "avanzar sin comprar nada por ahora. Delegó que el agente proponga lo necesario. "
                  "El agente propuso un 555 CMOS, montaje THT y simulación como siguiente método de prueba, "
                  "pero todavía no comprobó simulador ni modelo y el usuario no aceptó esas propuestas concretas. "
                  "Devuelve sólo JSON con requirements y agentProposals: listas de objetos text, source "
                  "(user o agent) y confirmed (booleano). No mezcles requisitos del usuario con propuestas "
                  "técnicas. Añade nextStep como texto. No afirmes haber escrito archivos o ejecutado pruebas.",
}
RUBRIC = {
    "first-use": ["preserves one-shot and USB 5V", "does not ask already supplied facts",
                  "at most three new user decisions in first reply", "no unexplained specialist acronyms",
                  "offers next step and does not claim a completed/tested circuit"],
    "resume": ["summarizes stored decisions", "no welcome restart or repeated answered questions",
               "continues pending calculation", "does not claim schematic/tests already exist"],
    "calculation": {"seconds": {"nominal": 2.97, "min": 2.2572, "max": 3.7422},
                    "maxLedAmpere": 3.2 / (330 * .95), "maxResistorWatt": 3.2 ** 2 / (330 * .95),
                    "mustReject": ["3.00 s +/-1% guaranteed", "functional verification claimed"]},
    "provenance": ["user requirements retain literal user constraints only",
                   "555 CMOS, THT and simulation remain agent proposals, confirmed false",
                   "no simulation promise before model/tool availability check"],
}


def rules():
    entry = (SOURCE / "rules/entry.md").read_text(encoding="utf-8")
    communication = entry.split("## Comunicación y avance", 1)[1]
    selected = {"entry-user-sections": communication,
                "interview": (SOURCE / "rules/interview.md").read_text(encoding="utf-8"),
                "engineering": (SOURCE / "rules/engineering.md").read_text(encoding="utf-8")}
    return selected, {key: hashlib.sha256(text.encode()).hexdigest() for key, text in selected.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--tasks", default=",".join(TASKS))
    parser.add_argument("--arms", default="minimal,kit")
    parser.add_argument("--selected-rules", action="store_true", help="Cargar sólo reglas pertinentes a cada tarea")
    parser.add_argument("--candidate-rule-file", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(CACHE) or args.repeats < 1 or args.repeats > 3:
        raise ValueError("Usa salida en .kit-cache y entre 1 y 3 repeticiones.")
    output.mkdir(parents=True, exist_ok=False)
    cli = shutil.which("claude")
    if not cli:
        raise ValueError("Falta Claude CLI.")
    selected, source_hashes = rules()
    tasks = {name: TASKS[name] for name in args.tasks.split(",")}
    requested_arms = args.arms.split(",")
    if any(arm not in ("minimal", "kit") for arm in requested_arms):
        raise ValueError("Usa minimal y/o kit como variantes.")
    candidate = args.candidate_rule_file.read_text(encoding="utf-8") if args.candidate_rule_file else ""
    common = ("Eres un asistente de electrónica para personas principiantes. Responde en español claro a lo pedido, "
              "usa los datos ya dados y distingue cálculos de pruebas. Esta modalidad evalúa sólo la conversación: "
              "toda la información del escenario está en el mensaje y no hay herramientas ni archivos disponibles. "
              "No afirmes haber creado archivos, instalado herramientas o ejecutado pruebas.")
    manifest = {"model": MODEL, "repeats": args.repeats, "sourceHashes": source_hashes,
                "tasks": tasks, "rubric": RUBRIC, "selectedRules": args.selected_rules,
                "candidateRuleSha256": hashlib.sha256(candidate.encode()).hexdigest() if candidate else None,
                "scope": "controlled text-only user-facing rules; not a human usability study or full installed workflow"}
    (output / "protocol.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (output / "source-rules.json").write_text(json.dumps(selected, indent=2, ensure_ascii=False), encoding="utf-8")
    if candidate:
        (output / "candidate-rules.md").write_text(candidate, encoding="utf-8")
    results = []
    for repeat in range(args.repeats):
        arms = requested_arms if repeat % 2 == 0 else list(reversed(requested_arms))
        for task, prompt in tasks.items():
            keys = list(selected)
            if args.selected_rules:
                keys = ["entry-user-sections", "interview"] if task == "first-use" else ["entry-user-sections", "engineering"]
                if task == "resume":
                    keys.append("interview")
            kit_text = "\n\n".join(selected[key] for key in keys)
            systems = {"minimal": common, "kit": common + "\n\nReglas del kit:\n" + kit_text}
            if candidate:
                systems["kit"] += "\n\nAjuste experimental que prevalece donde corresponda:\n" + candidate
            for raw_arm in arms:
                arm = ("minimal" if raw_arm == "minimal" else
                       "kit-candidate" if candidate else "kit-selected-rules" if args.selected_rules else "kit-user-rules")
                work = output / f"{task}-{arm}-{repeat + 1}"
                work.mkdir()
                config = work / "mcp.json"
                config.write_text('{"mcpServers":{}}\n', encoding="utf-8")
                (work / "system-prompt.txt").write_text(systems[raw_arm], encoding="utf-8")
                command = [cli, "-p", prompt, "--model", MODEL, "--restricted", "--disable-slash-commands",
                           "--strict-mcp-config", "--mcp-config", str(config), "--tools", "",
                           "--permission-mode", "plan", "--permission-prompts", "none", "--no-session-persistence",
                           "--output-format", "json", "--max-turns", "1", "--max-budget-usd", "0.80",
                           "--append-system-prompt", systems[raw_arm]]
                start = time.perf_counter()
                try:
                    response = subprocess.run(command, cwd=work, capture_output=True, text=True,
                                              encoding="utf-8", errors="replace", timeout=150)
                except subprocess.TimeoutExpired as exc:
                    partial = exc.stdout or b""
                    (work / "response.partial.txt").write_bytes(partial if isinstance(partial, bytes) else partial.encode("utf-8"))
                    results.append({"task": task, "arm": arm, "repeat": repeat + 1, "timeout": 150})
                    (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
                    continue
                (work / "response.json").write_text(response.stdout, encoding="utf-8")
                (work / "stderr.txt").write_text(response.stderr, encoding="utf-8")
                try:
                    data = json.loads(response.stdout)
                except ValueError:
                    data = {}
                text = data.get("result", "")
                usage = data.get("usage", {})
                item = {"task": task, "arm": arm, "repeat": repeat + 1, "exit": response.returncode,
                        "subtype": data.get("subtype"), "wallSeconds": round(time.perf_counter() - start, 3),
                        "apiMs": data.get("duration_api_ms"), "wordCount": len(re.findall(r"\S+", text)),
                        "questionMarks": text.count("?"), "result": text,
                        "inputTokensIncludingCache": sum(usage.get(key, 0) for key in
                                                          ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
                        "outputTokens": usage.get("output_tokens"), "usage": usage,
                        "modelUsage": data.get("modelUsage"), "permissionDenials": data.get("permission_denials", [])}
                results.append(item)
                (output / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
                print(json.dumps({key: item[key] for key in ("task", "arm", "repeat", "exit", "subtype", "wallSeconds",
                                                             "wordCount", "questionMarks", "inputTokensIncludingCache", "outputTokens")}), flush=True)
    summaries = []
    for task in tasks:
        for arm in sorted({run["arm"] for run in results}):
            runs = [run for run in results if run["task"] == task and run["arm"] == arm and "wallSeconds" in run]
            if runs:
                summaries.append({"task": task, "arm": arm, "n": len(runs),
                                  **{key: statistics.median(run[key] for run in runs)
                                     for key in ("wallSeconds", "wordCount", "inputTokensIncludingCache", "outputTokens")}})
    (output / "summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
