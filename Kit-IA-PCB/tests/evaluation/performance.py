"""Measure prompt-preflight latency in a disposable installed product, without model calls."""
from __future__ import annotations

import argparse
import cProfile
import io
import json
import os
from pathlib import Path
import pstats
import statistics
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parents[2]
CACHE = (SOURCE / ".kit-cache").resolve()


def confined(value):
    path = Path(value).resolve()
    if not path.is_relative_to(CACHE) or path == CACHE:
        raise ValueError("La evaluación sólo admite copias dentro de .kit-cache.")
    return path


def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--extra-docs", type=int, default=100)
    parser.add_argument("--extra-modules", type=int, default=30)
    args = parser.parse_args()
    root, output = confined(args.product), confined(args.output)
    if args.repeats < 3 or args.repeats > 10:
        raise ValueError("Usa entre 3 y 10 repeticiones.")
    output.mkdir(parents=True, exist_ok=False)
    config = read(root / ".pcb-kit/project.json")
    kit = (root / config["kitPath"]).resolve()
    if not kit.is_relative_to(root):
        raise ValueError("El kit debe pertenecer a la copia de producto.")
    docs, code = root / "docs/evaluation-latency", root / "firmware/evaluation_latency"
    if (docs.exists() and any(docs.iterdir())) or (code.exists() and any(code.iterdir())):
        raise ValueError("La copia ya contiene un corpus de rendimiento; usa una copia limpia.")
    docs.mkdir(parents=True, exist_ok=True)
    code.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
           "GIT_CEILING_DIRECTORIES": str(root.parent)}
    results = []

    def run(label):
        before = {name: read(root / folder / "provenance.json").get("builtAt")
                  for name, folder in (("crg", ".code-review-graph"), ("graphify", "graphify-out"))}
        began = time.perf_counter()
        response = subprocess.run([sys.executable, str(kit / "scripts/preflight.py"), "--root", str(root)],
                                  cwd=root, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=300)
        elapsed = time.perf_counter() - began
        data = json.loads(response.stdout)
        if response.returncode or not data.get("ok"):
            (output / "failure.json").write_text(json.dumps({"stdout": data, "stderr": response.stderr}, indent=2),
                                                encoding="utf-8")
            raise RuntimeError("Preflight falló; ver failure.json")
        rebuilt = [name for name, folder in (("crg", ".code-review-graph"), ("graphify", "graphify-out"))
                   if read(root / folder / "provenance.json").get("builtAt") != before[name]]
        item = {"scenario": label, "wallSeconds": round(elapsed, 4),
                "internalSeconds": data["elapsedSeconds"], "rebuilt": rebuilt,
                "files": {name: value["files"] for name, value in data["graphs"].items()},
                "stdoutBytes": len(response.stdout.encode("utf-8"))}
        results.append(item)
        (output / "runs.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps(item), flush=True)

    run("initial-alignment")
    for _ in range(args.repeats):
        run("small-no-change")
    for revision in range(3):
        (docs / "requirements.md").write_text(f"# Requisito de prueba\n\nRevisión {revision}: indicador luminoso.\n", encoding="utf-8")
        run("small-markdown-change")
    for revision in range(3):
        (code / "controller.py").write_text(f"REVISION = {revision}\n\ndef state():\n    return REVISION\n", encoding="utf-8")
        run("small-code-change")
    for index in range(args.extra_docs):
        (docs / f"note_{index:03}.md").write_text(
            f"# Módulo {index}\n\n" + "Requisito sintético con fuente, restricción y comprobación local.\n" * 30,
            encoding="utf-8")
    for index in range(args.extra_modules):
        (code / f"module_{index:03}.py").write_text(
            f"MODULE = {index}\n\ndef transform(value):\n    return value + MODULE\n", encoding="utf-8")
    run("scaled-build")
    for _ in range(args.repeats):
        run("scaled-no-change")
    for revision in range(3):
        (docs / "requirements.md").write_text(f"# Requisito de prueba\n\nRevisión ampliada {revision}.\n", encoding="utf-8")
        run("scaled-markdown-change")
    for revision in range(3):
        (code / "controller.py").write_text(f"REVISION = {revision + 10}\n\ndef state():\n    return REVISION\n", encoding="utf-8")
        run("scaled-code-change")

    # Profile one warm freshness check; this does not include model inference.
    sys.path.insert(0, str(kit / "scripts"))
    os.environ["GIT_CEILING_DIRECTORIES"] = str(root.parent)
    import context
    profiler = cProfile.Profile()
    profiler.runcall(context.status, root)
    profiler.dump_stats(str(output / "warm-status.prof"))
    profile_text = io.StringIO()
    pstats.Stats(profiler, stream=profile_text).sort_stats("cumulative").print_stats(20)
    (output / "warm-status.txt").write_text(profile_text.getvalue(), encoding="utf-8")
    summary = {}
    for label in sorted({item["scenario"] for item in results}):
        samples = [item["wallSeconds"] for item in results if item["scenario"] == label]
        summary[label] = {"n": len(samples), "medianSeconds": round(statistics.median(samples), 4),
                          "minSeconds": min(samples), "maxSeconds": max(samples)}
    summary["artifactBytes"] = {"crg": (root / ".code-review-graph/graph.db").stat().st_size,
                                "graphify": (root / "graphify-out/graph.json").stat().st_size}
    summary["control"] = {"python": sys.version.split()[0], "repeats": args.repeats,
                          "syntheticDocs": args.extra_docs, "syntheticModules": args.extra_modules,
                          "scope": "local overhead before agent; not total task time or solution quality"}
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"summary": summary}), flush=True)


if __name__ == "__main__":
    main()
