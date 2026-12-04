"""Bounded local CRG/Graphify builds with hashes; no LLM extraction."""
from __future__ import annotations
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import struct
import sys
import tempfile
import time
from common import (atomic, digest, files_snapshot, head_commit, inside, json_text,
                    now, project, read_json, run, utf8_io, venv_python)

CODE = {".py", ".c", ".cpp", ".h", ".hpp", ".js", ".ts", ".rs", ".go", ".java",
        ".sh", ".ps1", ".v", ".sv"}
OUT = {"crg": ".code-review-graph/graph.db", "graphify": "graphify-out/graph.json"}


def artifact_hash(tool, output):
    if tool != "crg":
        return digest(output)
    # Hash a consistent logical snapshot, including committed WAL content.
    h = hashlib.sha256()
    with closing(sqlite3.connect(output.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        db.execute("BEGIN")
        schemas = list(db.execute("SELECT name,type,sql FROM sqlite_master "
                                  "WHERE name NOT LIKE 'sqlite_%' ORDER BY name"))
        for name, kind, sql in schemas:
            h.update(json_text([name, kind, sql]).encode("utf-8"))
            if kind != "table":
                continue
            quoted = '"' + name.replace('"', '""') + '"'
            columns = list(db.execute("PRAGMA table_info(" + quoted + ")"))
            ordering = ",".join('"' + c[1].replace('"', '""') + '"' for c in columns)
            for row in db.execute("SELECT * FROM " + quoted + (" ORDER BY " + ordering if ordering else "")):
                canonical = []
                for value in row:
                    if isinstance(value, float):
                        canonical.append(["float64", struct.pack(">d", value).hex()])
                    elif isinstance(value, bytes):
                        canonical.append(["bytes", value.hex()])
                    else:
                        canonical.append([type(value).__name__, value])
                h.update(json_text(canonical).encode("utf-8"))
    return h.hexdigest()


def publish_crg(source, output):
    # SQLite backup commits to the same database, preserving readers/open MCPs.
    deadline = time.monotonic() + 30
    def progress(status, remaining, total):
        if time.monotonic() > deadline:
            raise TimeoutError("La base CRG está ocupada; la publicación no se completó.")
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(output, timeout=30)) as dst:
        src.backup(dst, pages=256, sleep=0.05, progress=progress)


def snapshot(root, kit, tool, commit=False):
    policy = read_json(kit / "kit.json")
    roots = policy["context"]["roots"] + [(kit / "scripts").relative_to(root).as_posix()]
    if tool == "graphify":
        roots += [(kit / x).relative_to(root).as_posix() for x in ("rules", "skills", "docs")]
    extensions = CODE | ({".md", ".txt", ".rst"} if tool == "graphify" else set())
    files = files_snapshot(root, roots, extensions, policy["context"]["maxFileBytes"],
                           policy["context"]["maxFiles"])
    return {"root": str(root), "files": files, "kitHash": digest(kit / "kit.json"),
            "builderHash": digest(Path(__file__)), "version": policy["tools"][tool]["version"],
            "gitCommit": head_commit(root) if commit is False else commit}


def status(root, tools=None):
    root, kit, _ = project(root)
    commit, result = head_commit(root), {}
    for tool in tools or OUT:
        rel = OUT[tool]
        output = inside(root, rel)
        provenance = read_json(output.parent / "provenance.json", {})
        expected = snapshot(root, kit, tool, commit)
        fresh = output.is_file() and provenance.get("snapshot") == expected
        if fresh:
            fresh = provenance.get("artifactHash") == artifact_hash(tool, output)
        result[tool] = {"fresh": fresh, "files": len(expected["files"]), "output": rel,
                        "mode": "local-structural; no LLM, no embeddings"}
    return result


def no_network(*args, **kwargs):
    raise RuntimeError("La extracción de contexto del kit no permite conexiones de red.")


def worker(root, tool, payload, target):
    root, kit, _ = project(root)
    payload, target = inside(root, payload), inside(root, target)
    # Extraction uses Python parsers. Any attempted network connection fails.
    socket.socket.connect = no_network
    socket.socket.connect_ex = no_network
    socket.create_connection = no_network
    snapshot_data = read_json(payload)
    import importlib.metadata
    distribution = read_json(kit / "kit.json")["tools"][tool]["package"]
    if importlib.metadata.version(distribution) != snapshot_data["version"]:
        raise ValueError(f"Versión instalada de {tool} distinta de la versión fijada.")
    paths = [inside(root, p) for p in snapshot_data["files"]]
    if tool == "crg":
        from code_review_graph.graph import GraphStore
        from code_review_graph.parser import CodeParser
        from code_review_graph.postprocessing import run_post_processing
        parser = CodeParser(root)
        batch = []
        for path in paths:
            raw = path.read_bytes()
            if parser.detect_language(path) is None:
                raise ValueError(f"CRG no reconoce {path.name}")
            nodes, edges = parser.parse_bytes(path, raw)
            batch.append((str(path), nodes, edges, hashlib.sha256(raw).hexdigest()))
        store = GraphStore(target)
        try:
            store.store_file_batch(batch)
            report = run_post_processing(store)
            if report.get("warnings"):
                raise ValueError(f"CRG incompleto: {report['warnings']}")
            if set(store.get_all_files()) != {str(p) for p in paths}:
                raise ValueError("CRG no representa todo el corpus.")
            store.set_metadata("pcb_kit_root", str(root))
            store.commit()
            store._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            store.close()
    else:
        from graphify.extract import extract
        from graphify.build import build_from_json
        from graphify.export import to_json
        extraction = extract(paths, cache_root=root, parallel=False)
        if any(extraction.get("errors", [])):
            raise ValueError(f"Graphify incompleto: {extraction['errors']}")
        graph = build_from_json(extraction, directed=True, root=root)
        if not graph.nodes:
            raise ValueError("Graphify no produjo nodos.")
        # Structural extraction only; no clustering dependency needed for lookup.
        import networkx as nx
        communities = {i: sorted(group) for i, group in enumerate(nx.connected_components(graph.to_undirected()))}
        to_json(graph, communities, str(target), built_at_commit=snapshot_data["gitCommit"] or "")
        if not target.is_file():
            raise ValueError("Graphify no produjo el archivo esperado.")


def build(root, timeout=240):
    root, kit, _ = project(root)
    local = root / ".pcb-local"
    local.mkdir(exist_ok=True)
    lock = local / "context.lock"
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ValueError("Otro preflight sigue activo; no se usaron índices viejos.")
            time.sleep(0.1)
    os.close(fd)
    rebuilt, result = False, {}
    try:
        for tool, rel in OUT.items():
            result[tool] = status(root, [tool])[tool]
            if result[tool]["fresh"]:
                continue
            rebuilt = True
            before = snapshot(root, kit, tool)
            output = inside(root, rel)
            python = venv_python(root, tool)
            if not python.is_file():
                raise ValueError(f"Falta {tool}; vuelve a iniciar con --install.")
            with tempfile.TemporaryDirectory(prefix="context-", dir=local) as temporary:
                folder = Path(temporary)
                payload = folder / "sources.json"
                atomic(payload, json_text(before))
                target = folder / output.name
                remaining = max(1, deadline - time.monotonic())
                worker_result = run([python, __file__, "_worker", "--root", root, "--tool", tool,
                                     "--payload", payload, "--target", target], root, timeout=remaining)
                atomic(local / f"context-{tool}.log", worker_result.stdout + worker_result.stderr)
                if worker_result.returncode:
                    raise ValueError(f"{tool} falló; revisa .pcb-local/context-{tool}.log")
                if snapshot(root, kit, tool) != before:
                    raise ValueError("Las fuentes cambiaron durante el build; el índice anterior se conservó.")
                output.parent.mkdir(parents=True, exist_ok=True)
                if tool == "crg":
                    publish_crg(target, output)
                else:
                    os.replace(target, output)
                atomic(output.parent / "provenance.json",
                       json_text({"builtAt": now(), "snapshot": before, "artifactHash": artifact_hash(tool, output)}))
    finally:
        lock.unlink()
    # With nothing rebuilt the checks above are milliseconds old. A build takes long enough for
    # sources to change meanwhile, so after one every index is checked again.
    return status(root) if rebuilt else result


def main():
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cmd", choices=["build", "status", "preflight", "_worker"])
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--tool", choices=list(OUT))
    p.add_argument("--payload", type=Path)
    p.add_argument("--target", type=Path)
    a = p.parse_args()
    try:
        if a.cmd == "_worker":
            worker(a.root.resolve(), a.tool, a.payload, a.target)
            return 0
        data = build(a.root) if a.cmd in ("build", "preflight") else status(a.root)
        print(json_text(data))
        return 0 if all(v["fresh"] for v in data.values()) else 2
    except Exception as exc:
        print(f"Contexto no actualizado: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
