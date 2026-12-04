"""Case J: measure the layout tools on a copy of a real product board (never on the original).

Strips the routing of a finished board, then routes it twice with the kit's Freerouting: as placed (before) and
after `layout.py orient --apply` plus `layout.py simplify` (after). Reports copper, vias, segments, bends and DRC.
Needs KiCad 10 (kicad-cli and its Python) and the router installed under the product (.pcb-local/tools/router)."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOURCE / "scripts"))
import layout_pcb as L  # noqa: E402
import sexp  # noqa: E402

DSN = ("import sys, pcbnew\n"
       "b = pcbnew.LoadBoard(sys.argv[1])\n"
       "if sys.argv[2].endswith('.dsn'):\n    pcbnew.ExportSpecctraDSN(b, sys.argv[2])\n"
       "else:\n    pcbnew.ImportSpecctraSES(b, sys.argv[2]); pcbnew.SaveBoard(sys.argv[3], b)\n")


def route(java, jar, kicad_python, board, out, work):
    script = work / "dsn.py"
    script.write_text(DSN.replace("\n", "\n"), encoding="utf-8")
    dsn, ses = work / (out + ".dsn"), work / (out + ".ses")
    subprocess.run([str(kicad_python), str(script), str(board), str(dsn)], check=True, capture_output=True)
    subprocess.run([str(java), "-jar", str(jar), "-de", str(dsn), "-do", str(ses), "-mp", "20", "-mt", "1"],
                   check=True, capture_output=True, timeout=1800)
    routed = work / (out + ".kicad_pcb")
    subprocess.run([str(kicad_python), str(script), str(board), str(ses), str(routed)], check=True, capture_output=True)
    return routed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", type=Path, required=True, help="Producto con hardware/ y .pcb-local/tools/router")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cache = (SOURCE / ".kit-cache").resolve()
    out = args.output.resolve()
    if not out.is_relative_to(cache):
        raise ValueError("La evaluación sólo escribe dentro de .kit-cache.")
    out.mkdir(parents=True)
    hardware = out / "hardware"
    shutil.copytree(args.product / "hardware", hardware)
    board = next(hardware.glob("*.kicad_pcb"))
    board_text = board.read_text(encoding="utf-8")
    parsed = L.Board(board_text)
    board.write_text(sexp.splice(board_text, [(n.node.start, n.node.end, "") for n in parsed.segments + parsed.arcs + parsed.vias]),
                     encoding="utf-8")
    router = args.product / ".pcb-local/tools/router"
    import bootstrap
    java = bootstrap.router_java(args.product)
    if not java:
        raise ValueError("El producto no tiene el autoruteo instalado (bootstrap.py init --install).")
    jar = router / "freerouting.jar"
    import layout
    kicad_python = layout.kicad_python()
    run = lambda *a: subprocess.run([sys.executable, str(SOURCE / "scripts/layout.py"), *a, "--root", str(out)],
                                    check=True, capture_output=True, text=True, encoding="utf-8").stdout
    before = route(java, jar, kicad_python, board, "before", out)
    subprocess.run([sys.executable, str(SOURCE / "scripts/pcb_edit.py"), "stage", "--root", str(out), "--case", "orient"],
                   check=True, capture_output=True)
    orient = json.loads(run("orient", "--case", "orient", "--apply"))
    oriented = out / ".pcb-local/edit-candidates/orient" / board.name
    routed = route(java, jar, kicad_python, oriented, "oriented", out)
    subprocess.run([sys.executable, str(SOURCE / "scripts/pcb_edit.py"), "stage", "--root", str(out), "--case", "simplify"],
                   check=True, capture_output=True)
    shutil.copy2(routed, out / ".pcb-local/edit-candidates/simplify" / board.name)
    simplify = json.loads(run("simplify", "--case", "simplify"))
    after = out / ".pcb-local/edit-candidates/simplify" / board.name
    compare = json.loads(run("compare", "--before", str(before), "--after", str(after)))
    report = {"reoriented": [(c["ref"], c["from"], c["to"]) for c in orient["changes"]],
              "simplify": {k: simplify[k] for k in ("status", "edits", "drc")}, "compare": compare}
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["compare"].get("delta"), ensure_ascii=False))


if __name__ == "__main__":
    main()
