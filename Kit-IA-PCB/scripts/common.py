"""Shared local operations. Python 3.11+, standard library only."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import datetime as dt


def utf8_io():
    """Piped output on Windows defaults to the ANSI code page; agents and hook clients read UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass  # a replaced stream (tests, embedding) keeps its own encoding


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def stamp():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def inside(root, value):
    root = Path(root).resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Ruta fuera del proyecto: {value}")
    return path


def read_json(path, default=None):
    return json.loads(Path(path).read_text(encoding="utf-8-sig")) if Path(path).is_file() else default


def json_text(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def atomic(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".pcb-write-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(text)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def identity(root):
    def git(*args):
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=15)
        return result.stdout.strip() if result.returncode == 0 else None
    if not shutil.which("git"):
        return {"branch": None, "commit": None, "dirty": None}
    return {"branch": git("branch", "--show-current"), "commit": git("rev-parse", "HEAD"),
            "dirty": git("status", "--porcelain")}


def head_commit(root):
    """Current commit with one git process; identity() spends three to add branch and dirty state."""
    if not shutil.which("git"):
        return None
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=15)
    return result.stdout.strip() if result.returncode == 0 else None


def project(root):
    root = Path(root).resolve()
    config = read_json(root / ".pcb-kit/project.json")
    if not config or config.get("schemaVersion") != 1:
        raise ValueError("Primero inicia el proyecto con Kit-IA-PCB/iniciar.ps1.")
    for directory in (".pcb-kit", ".pcb-local", ".pcb-context", ".code-review-graph", "graphify-out",
                      "docs", "docs/project", "docs/planning", "docs/decisions", "docs/sessions",
                      "docs/verification", "docs/verification/runs", "docs/manufacturing",
                      ".pcb-local/hooks", ".pcb-local/venvs", ".pcb-local/backups",
                      "hardware", "firmware", "releases"):
        inside(root, directory)
    return root, inside(root, config["kitPath"]), config


def clean_env():
    env = dict(os.environ)
    for key in list(env):
        if key in {"ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
                   "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX"}:
            env.pop(key, None)
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", GRAPHIFY_QUERY_LOG_DISABLE="1",
               GRAPHIFY_GOOGLE_WORKSPACE="0", GRAPHIFY_NO_TIPS="1")
    return env


def run(command, root, timeout=120):
    return subprocess.run([str(x) for x in command], cwd=root, env=clean_env(),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def kicad_cli():
    custom = os.environ.get("PCB_KICAD_CLI")
    if custom:
        candidate = Path(custom)
        if not candidate.is_file():
            raise ValueError("PCB_KICAD_CLI no apunta a un ejecutable.")
        return candidate.resolve()
    found = shutil.which("kicad-cli")
    if found:
        return Path(found)
    if os.name == "nt":
        folder = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "KiCad"
        candidates = list(folder.glob("*/bin/kicad-cli.exe"))
        def version_key(p):
            return tuple(int(x) if x.isdigit() else 0 for x in p.parents[1].name.split("."))
        if candidates:
            return sorted(candidates, key=version_key)[-1]
    for name in ["/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli", "/usr/bin/kicad-cli"]:
        if Path(name).is_file():
            return Path(name)
    return None


def uv_executable():
    """Find the existing local uv installation without changing the user's PATH."""
    found = shutil.which("uv")
    if found:
        return Path(found)
    if os.name == "nt":
        candidates = []
        for key, suffix in (("LOCALAPPDATA", "Microsoft/WinGet/Links/uv.exe"),
                            ("USERPROFILE", ".local/bin/uv.exe")):
            base = os.environ.get(key)
            if base and Path(base).is_absolute():
                candidates.append(Path(base) / suffix)
        for candidate in candidates:
            if candidate.is_file():
                return candidate
    return None


def venv_python(root, name):
    folder = inside(root, f".pcb-local/venvs/{name}")
    return folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def venv_entry(root, name, entry):
    return venv_python(root, name).parent / (entry + (".exe" if os.name == "nt" else ""))


def files_snapshot(root, roots, extensions, max_bytes=2097152, max_files=3000):
    result = {}
    excluded = {".git", ".pcb-local", ".pcb-context", ".code-review-graph", "graphify-out",
                "__pycache__", "node_modules", ".venv", "releases", "private", "licensed", ".uames"}
    for rel in roots:
        folder = inside(root, rel)
        if not folder.exists():
            continue
        for directory, children, names in os.walk(folder, followlinks=False):
            children[:] = [x for x in children if x not in excluded and
                           not Path(directory, x).is_symlink()]
            for name in names:
                path = Path(directory, name)
                if path.is_symlink() or path.suffix.lower() not in extensions:
                    continue
                if name.startswith(".env") or any(x in name.lower() for x in ("secret", "credential")):
                    continue
                path = inside(root, path)
                if path.stat().st_size > max_bytes:
                    raise ValueError(f"Fuente demasiado grande para indexar: {path.relative_to(root)}")
                result[path.relative_to(root).as_posix()] = digest(path)
                if len(result) > max_files:
                    raise ValueError("Corpus demasiado grande; reduce context.roots en kit.json.")
    return dict(sorted(result.items()))


def hardware_snapshot(root):
    # KiCad boards routinely exceed the smaller bound used for context inputs.
    # Hash their sources without loading them into an agent index.
    return files_snapshot(root, ["hardware"],
                          {".kicad_sch", ".kicad_pcb", ".kicad_pro", ".kicad_dru",
                           ".kicad_sym", ".kicad_mod", ".kicad_wks", ".json"},
                          max_bytes=64 * 1024 * 1024)
