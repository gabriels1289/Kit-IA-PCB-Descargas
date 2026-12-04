"""Minimal KiCad S-expression reader that keeps character spans, so edits are text splices.

KiCad rewrites whole files when it saves; the kit instead changes only the spans it owns and lets
kicad-cli judge the result. Atoms and quoted strings both come back as str."""
from __future__ import annotations


class Node:
    __slots__ = ("items", "start", "end")

    def __init__(self, start):
        self.items = []
        self.start = start
        self.end = start

    @property
    def head(self):
        return self.items[0] if self.items and isinstance(self.items[0], str) else None

    def nodes(self, name=None):
        return [x for x in self.items if isinstance(x, Node) and (name is None or x.head == name)]

    def find(self, name):
        return next((x for x in self.items if isinstance(x, Node) and x.head == name), None)

    def atoms(self):
        return [x for x in self.items[1:] if isinstance(x, str)]

    def number(self, name, index=0, default=None):
        node = self.find(name)
        values = node.atoms() if node else []
        try:
            return float(values[index])
        except (IndexError, ValueError):
            return default

    def text(self, name, default=None):
        node = self.find(name)
        values = node.atoms() if node else []
        return values[0] if values else default


def parse(text):
    root, stack, i, n = Node(0), [], 0, len(text)
    stack.append(root)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == "(":
            node = Node(i)
            stack[-1].items.append(node)
            stack.append(node)
            i += 1
        elif c == ")":
            if len(stack) < 2:
                raise ValueError("Paréntesis de cierre sin apertura.")
            stack[-1].end = i + 1
            stack.pop()
            i += 1
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            if j >= n:
                raise ValueError("Cadena sin cerrar.")
            stack[-1].items.append(text[i + 1:j].replace('\\"', '"').replace("\\\\", "\\"))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in " \t\r\n()":
                j += 1
            stack[-1].items.append(text[i:j])
            i = j
    if len(stack) != 1:
        raise ValueError("Paréntesis sin cerrar.")
    return root.items[0] if root.items else root


def splice(text, edits):
    """edits: (start, end, replacement) with non-overlapping spans; applied from the end."""
    ordered = sorted(edits, key=lambda e: e[0], reverse=True)
    for (start, end, _), (next_start, next_end, _) in zip(ordered, ordered[1:]):
        if next_end > start:
            raise ValueError("Ediciones superpuestas.")
    for start, end, replacement in ordered:
        text = text[:start] + replacement + text[end:]
    return text
