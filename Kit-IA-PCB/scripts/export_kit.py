"""Build a clean, portable kit ZIP; never bundle local project caches."""
from __future__ import annotations
import argparse
from pathlib import Path
import zipfile
from common import atomic, digest, inside, json_text, read_json, utf8_io

KIT = Path(__file__).resolve().parents[1]
FILES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md", "README.html", "CHANGELOG.md", "kit.json", "agent-install-prompt.md", "INICIAR.cmd",
         "iniciar.ps1", "iniciar.sh", ".gitignore", ".gitattributes"}
DIRECTORIES = {"scripts", "rules", "skills", "templates", "integrations", "docs", "tests", ".github"}


def export(include_sources=False):
    version = read_json(KIT / "kit.json")["version"]
    destination = inside(KIT, f"dist/Kit-IA-PCB-{version}.zip")
    destination.parent.mkdir(exist_ok=True)
    candidates = []
    for child in KIT.iterdir():
        if child.is_file() and (child.name in FILES or (include_sources and child.suffix == ".pdf")):
            candidates.append(child)
        elif child.is_dir() and child.name in DIRECTORIES:
            candidates.extend(p for p in child.rglob("*") if p.is_file() and not p.is_symlink()
                              and "__pycache__" not in p.parts and p.suffix != ".pyc"
                              and "private" not in p.parts and "licensed" not in p.parts
                              and ".uames" not in p.parts)
    sources = {p.relative_to(KIT).as_posix(): digest(inside(KIT, p)) for p in candidates}
    temporary = destination.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(candidates):
                archive.write(path, "Kit-IA-PCB/" + path.relative_to(KIT).as_posix())
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip():
                raise ValueError("ZIP inválido.")
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    atomic(destination.with_suffix(".manifest.json"), json_text({"version": version, "files": sources,
           "zipSha256": digest(destination), "includesSourcePdf": include_sources}))
    return destination


if __name__ == "__main__":
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--include-sources", action="store_true")
    a = p.parse_args()
    print(export(a.include_sources))
