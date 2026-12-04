"""Generate an offline HTML edition from the canonical README.md."""
from __future__ import annotations
import hashlib
import html
import json
from pathlib import Path
from common import atomic, read_json, utf8_io

KIT = Path(__file__).resolve().parents[1]
CSS = """
:root{--paper:#fbfaf5;--ink:#21382e;--muted:#607268;--line:#dce3d9;--accent:#236a4b;--code:#142b22}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:30px}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.7 system-ui,-apple-system,Segoe UI,sans-serif}
a{color:var(--accent);text-underline-offset:3px}a:focus-visible,button:focus-visible{outline:3px solid #d9a443;outline-offset:4px}
.shell{max-width:1320px;margin:auto;display:grid;grid-template-columns:250px minmax(0,1fr);gap:72px;padding:48px 40px 90px}
aside{position:sticky;top:34px;align-self:start}.brand{font-size:19px;font-weight:800;letter-spacing:.02em}
.version{font-size:12px;background:#dcebdd;padding:4px 10px;border-radius:20px;display:inline-block;margin:12px 0 26px}
nav{font-size:14px;max-height:calc(100vh - 260px);overflow-y:auto}nav ul{list-style:none;padding:0;margin:0}nav li{margin:10px 0}nav a{color:var(--muted);text-decoration:none}
nav a:hover{color:var(--accent)}.meta{font-size:12px;color:var(--muted);margin-top:32px}
main{min-width:0;max-width:880px}main img{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:10px;margin:22px 0}.eyebrow{font-size:12px;font-weight:750;letter-spacing:.16em;text-transform:uppercase;color:var(--accent)}
h1{font-size:clamp(32px,4vw,52px);letter-spacing:-.045em;line-height:1.13;margin:12px 0 28px;max-width:800px}
h2{font-size:28px;letter-spacing:-.025em;margin:58px 0 18px;padding-top:18px;border-top:1px solid var(--line)}
h3{font-size:21px;margin-top:32px}p{margin:17px 0}main>p:first-of-type{font-size:21px;color:#52665a}
li{margin:10px 0}li p{margin:8px 0}strong{font-weight:740}
pre{position:relative;margin:26px 0;background:var(--code);color:#ecf3e7;padding:25px 24px;border-radius:12px;overflow:auto;line-height:1.6}
code{font:14px/1.65 ui-monospace,SFMono-Regular,Consolas,monospace}p code,li code{background:#e7ece3;padding:2px 5px;border-radius:4px}
.table-scroll{overflow-x:auto;margin:25px 0;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:13px 16px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:#edf2e9;color:#3a5544;font-size:13px}tr:last-child td{border-bottom:0}td:first-child{font-weight:650}
.copy{display:block;margin-left:auto;background:#345646;color:#f4f7ed;border:0;border-radius:5px;padding:5px 10px;cursor:pointer;font:12px system-ui}
.notice{background:#edf4e9;border-left:3px solid var(--accent);padding:14px 18px;margin:28px 0;font-size:14px}
footer{border-top:1px solid var(--line);margin-top:60px;padding-top:20px;color:var(--muted);font-size:13px}
@media(max-width:900px){.shell{grid-template-columns:1fr;gap:18px;padding:26px 22px 50px}aside{position:static}nav{display:none}
.version{margin:8px 0}.meta{display:none}main>p:first-of-type{font-size:19px}h2{font-size:25px;margin-top:42px}pre{padding:18px 16px}}
@media print{body{background:white;color:black;font-size:11pt}.shell{display:block;padding:0}aside,.eyebrow,.copy{display:none}
h1{font-size:28pt}h2{font-size:18pt;break-after:avoid}pre{white-space:pre-wrap;background:#f1f1f1;color:black}table{font-size:10pt}
.table-scroll{overflow:visible}a{color:black}footer{font-size:9pt}}
"""
JS = """
document.querySelectorAll('pre').forEach(pre=>{
  const button=document.createElement('button');button.className='copy';button.type='button';button.textContent='Copiar';
  button.addEventListener('click',async()=>{
    const text=pre.querySelector('code').textContent;
    try{await navigator.clipboard.writeText(text);button.textContent='Copiado';}
    catch{const range=document.createRange();range.selectNodeContents(pre.querySelector('code'));const s=getSelection();s.removeAllRanges();s.addRange(range);button.textContent='Seleccionado';}
    setTimeout(()=>button.textContent='Copiar',1800);
  });pre.insertBefore(button,pre.firstChild);
});
"""


def render():
    try:
        import markdown
    except ImportError as exc:
        raise SystemExit("Ejecuta: uv run --with Markdown==3.8.2 python scripts/render_readme.py") from exc
    source = (KIT / "README.md").read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"],
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    body = md.convert(source).replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    version = html.escape(read_json(KIT / "kit.json")["version"])
    sha = hashlib.sha256(source.encode("utf-8")).hexdigest()
    output = ('<!doctype html>\n<html lang="es-AR"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1">'
              '<meta name="readme-sha256" content="' + sha + '">'
              '<title>Kit IA PCB · Guía de uso</title><style>' + CSS + '</style></head><body>'
              '<div class="shell"><aside><div class="brand">Kit IA PCB</div><span class="version">Versión ' +
              version + '</span><nav aria-label="Contenido">' + md.toc +
              '</nav><div class="meta">Guía completa · funciona sin conexión<br><a href="README.md">Abrir Markdown original</a></div>'
              '</aside><main><div class="eyebrow">De la idea a la placa</div>' + body +
              '<footer>Generado desde README.md. Las instrucciones y el contenido son los mismos; '
              'el Markdown es la fuente de mantenimiento.</footer></main></div><script>' + JS + '</script></body></html>\n')
    atomic(KIT / "README.html", output)
    return KIT / "README.html"


if __name__ == "__main__":
    utf8_io()
    print(render())
