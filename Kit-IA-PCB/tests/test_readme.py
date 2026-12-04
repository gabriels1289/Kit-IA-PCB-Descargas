"""The shipped HTML must match the current canonical README and have working navigation."""
from __future__ import annotations
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sha = None
        self.ids, self.anchors = set(), []
        self.resources = []
        self.links = []
    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "meta" and data.get("name") == "readme-sha256":
            self.sha = data.get("content")
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a" and data.get("href", "").startswith("#"):
            self.anchors.append(data["href"][1:])
        if tag == "a" and data.get("href"):
            self.links.append(data["href"])
        if tag in ("script", "img", "link") and (data.get("src") or data.get("href")):
            self.resources.append(data.get("src") or data.get("href"))


class ReadmeTests(unittest.TestCase):
    def test_html_is_current_and_navigation_is_complete(self):
        parser = Document()
        parser.feed((ROOT / "README.html").read_text(encoding="utf-8"))
        expected = hashlib.sha256((ROOT / "README.md").read_text(encoding="utf-8").encode()).hexdigest()
        self.assertEqual(expected, parser.sha, "Regenera README.html desde README.md")
        self.assertTrue(parser.anchors)
        self.assertTrue(all(x in parser.ids for x in parser.anchors))
        self.assertEqual([], parser.resources, "La guía debe abrir sin recursos externos")

    def test_local_guide_links_resolve(self):
        parser = Document()
        parser.feed((ROOT / "README.html").read_text(encoding="utf-8"))
        self.assertIn("instalar-tu-agente", parser.ids)
        for href in parser.links:
            link = urlsplit(href)
            if link.scheme or link.netloc or not link.path:
                continue
            target = ROOT / unquote(link.path)
            self.assertTrue(target.is_file(), href)
            if link.fragment == "problemas-al-empezar":
                self.assertIn("## Problemas al empezar", target.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
