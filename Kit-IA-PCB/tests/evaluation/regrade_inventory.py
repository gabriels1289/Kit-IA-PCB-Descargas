"""Preserve protocol-2 scores and separately correct its netlist-only symbol oracle."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from agent_read import CACHE, inventory, placed_symbols, schematic_sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.results_dir.resolve()
    if not root.is_relative_to(CACHE):
        raise ValueError("Sólo se admiten resultados bajo .kit-cache.")
    protocol = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    if protocol.get("protocolVersion") != 2:
        raise ValueError("Este corrector sólo corresponde al protocolo 2.")
    baseline = json.loads((root / "expected.json").read_text(encoding="utf-8"))
    root_sch = list((root / "oracle").glob("*.kicad_sch"))
    if len(root_sch) != 1:
        raise ValueError("Debe haber un único esquemático raíz de referencia.")
    symbols = placed_symbols(schematic_sources(root_sch[0]))
    physical = sorted((x["reference"], x["value"]) for x in symbols if not x["reference"].startswith("#"))
    netlist = sorted((x["reference"], x["value"]) for x in baseline["schematic_components"])
    if physical != netlist:
        raise ValueError("No coincide la referencia física con KiCad: no recalificar.")
    expected = inventory({**baseline, "schematic_components": symbols})
    results_file = root / "results.json"
    raw = results_file.read_bytes()
    corrected = []
    for run in json.loads(raw):
        try:
            observed = inventory(run["answer"])
            grades = {key: observed[key] == expected[key] for key in expected}
            observed_physical = sorted(x for x in observed["schematic_components"] if not x[0].startswith("#"))
            grades["netlistedPhysicalComponents"] = observed_physical == netlist
        except (KeyError, TypeError, ValueError):
            grades = {"format": False}
        corrected.append({"arm": run["arm"], "repeat": run["repeat"],
                          "originalGrades": run.get("grades"), "correctedGrades": grades})
    report = {"reason": "Protocol 2 requested all schematic components but netlist omits power/graphic symbols.",
              "originalResultsSha256": hashlib.sha256(raw).hexdigest(),
              "symbolCount": len(symbols), "netlistedPhysicalCount": len(netlist),
              "referenceMethod": "independent source parser; non-# references exactly match KiCad XML netlist",
              "scope": "unique sheet instances in this fixture", "runs": corrected}
    destination = root / "symbol-oracle-correction.json"
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
