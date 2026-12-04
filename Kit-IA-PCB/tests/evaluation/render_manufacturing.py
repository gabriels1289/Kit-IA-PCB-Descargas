"""Render candidate PDF pages and all Gerber/drill layers without changing sources.

Evaluation-only dependencies: gerbonara 1.4.0, pypdfium2 4.30.0, Pillow,
and a local Chromium browser. Not a DFM or dimensional acceptance test.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

CACHE = Path(__file__).resolve().parents[2] / ".kit-cache"
ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--deps", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    args = parser.parse_args()
    candidate, output, deps = (p.resolve() for p in (args.candidate, args.output, args.deps))
    if not all(p.is_relative_to(CACHE.resolve()) for p in (candidate, output, deps)):
        raise ValueError("Only disposable evaluations under .kit-cache are supported.")
    if output.is_relative_to(candidate):
        raise ValueError("Render outside the immutable candidate.")
    before = {p.relative_to(candidate).as_posix(): digest(p) for p in candidate.rglob("*") if p.is_file()}
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(deps))
    import pypdfium2 as pdfium
    from gerbonara import LayerStack
    from gerbonara.excellon import ExcellonFile
    from gerbonara.rs274x import GerberFile

    pdf_pages = []
    for path in sorted(candidate.rglob("*.pdf")):
        document = pdfium.PdfDocument(path)
        try:
            for index in range(len(document)):
                page = document[index]
                bitmap = page.render(scale=2)
                target = output / f"{path.stem}-page-{index + 1}.png"
                bitmap.to_pil().save(target)
                pdf_pages.append({"source": path.relative_to(candidate).as_posix(), "page": index + 1,
                                  "render": target.name, "sourceSha256": digest(path)})
                bitmap.close()
                page.close()
        finally:
            document.close()

    mapping = {"F_Cu.gtl": ("top", "copper"), "B_Cu.gbl": ("bottom", "copper"),
               "F_Mask.gts": ("top", "mask"), "B_Mask.gbs": ("bottom", "mask"),
               "F_Silkscreen.gto": ("top", "silk"), "B_Silkscreen.gbo": ("bottom", "silk"),
               "Edge_Cuts.gm1": ("mechanical", "outline")}
    layers = {}
    layer_sources = {}
    for suffix, key in mapping.items():
        matches = list((candidate / "gerbers").glob("*-" + suffix))
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one {suffix}, got {matches}")
        layers[key] = GerberFile.open(matches[0])
        layer_sources[key] = matches[0]
    drills = {}
    for kind in ("PTH", "NPTH"):
        matches = list((candidate / "drill").glob("*-" + kind + ".drl"))
        if len(matches) != 1:
            raise ValueError(f"Expected one {kind} drill")
        drills[kind] = ExcellonFile.open(matches[0])
    stack = LayerStack(graphic_layers=layers, drill_pth=drills["PTH"], drill_npth=drills["NPTH"])
    bounds = layers[("mechanical", "outline")].bounding_box()
    cards, layer_records = [], []

    def card(title, svg, flip_y=False):
        root = ET.fromstring(str(svg))
        if flip_y:
            # Pretty output preserves a different Y orientation than single-layer
            # CamFile.to_svg. Normalize to the same front-view convention.
            _, y, _, height = (float(v) for v in root.get("viewBox").split())
            group = ET.Element("{http://www.w3.org/2000/svg}g",
                               transform=f"translate(0 {2*y + height}) scale(1 -1)")
            group.extend(list(root))
            root[:] = [group]
        root.set("width", "100%")
        root.set("height", "320")
        cards.append(f"<section><h2>{html.escape(title)}</h2>{ET.tostring(root, encoding='unicode')}</section>")

    for key, layer in layers.items():
        title = " ".join(key)
        card(title, layer.to_svg(force_bounds=bounds, margin=2))
        path = layer_sources[key]
        layer_records.append({"layer": title, "source": path.relative_to(candidate).as_posix(),
                              "sha256": digest(path), "objects": len(layer.objects),
                              "boundsMm": layer.bounding_box(default=None)})
    for kind, layer in drills.items():
        card(kind + " drill", layer.to_svg(force_bounds=bounds, margin=2))
        layer_records.append({"layer": kind, "objects": len(layer.objects),
                              "boundsMm": layer.bounding_box(default=None)})
    for side in ("top", "bottom"):
        card(side + " composite" + (" (mirrored)" if side == "bottom" else ""),
             stack.to_pretty_svg(side=side, margin=2, use=False), flip_y=True)
    page = output / "gerber-layers.html"
    page.write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#ddd;"
                    "font:16px Arial}main{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;"
                    "padding:12px}section{background:white;padding:8px}h2{font-size:18px;margin:4px}"
                    "svg{display:block}</style><main>" + "".join(cards) + "</main>", encoding="utf-8")
    command = [str(args.browser.resolve()), "--headless", "--disable-gpu", "--hide-scrollbars",
               "--no-first-run", "--disable-background-networking", "--disable-extensions",
               "--user-data-dir=" + str(output / "browser-profile"), "--window-size=1800,1510",
               "--force-device-scale-factor=1", "--screenshot=" + str(output / "gerber-layers.png"), page.as_uri()]
    browser = subprocess.run(command, capture_output=True, text=True, timeout=60)
    (output / "browser.log").write_text(browser.stderr, encoding="utf-8")
    if browser.returncode or not (output / "gerber-layers.png").is_file():
        raise RuntimeError("Browser did not create the layer render; see browser.log")
    after = {p.relative_to(candidate).as_posix(): digest(p) for p in candidate.rglob("*") if p.is_file()}
    if before != after:
        raise ValueError("Candidate changed during rendering; review is invalid.")
    report = {"candidate": str(candidate), "candidateSourcesUnchanged": True,
              "pdfPages": pdf_pages, "layers": layer_records,
              "layerRender": "gerber-layers.png", "versions": {"gerbonara": "1.4.0", "pypdfium2": "4.30.0"},
              "limit": "Visual render only; no DFM certification, assembly fit or physical validation."}
    (output / "render-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
