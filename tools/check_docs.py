#!/usr/bin/env python3
"""Check repository Markdown links and local section targets in the reader guides."""
from pathlib import Path
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(?:\]\(|^\[[^\]\n]+\]:\s+)([^)\s]+)", re.M)
LABEL = re.compile(r"\]\[([^\]\n]+)\]")
DEFINITION = re.compile(r"^\[([^\]\n]+)\]: ", re.M)


def anchors(text):
    ids = set(re.findall(r'<a id="([^"]+)">', text))
    for title in re.findall(r"^#+ (.+)$", text, re.M):
        ids.add(re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-"))
    return ids


def check():
    pages = {p.resolve(): p.read_text(encoding="utf-8")
             for pattern in ("*.md", "docs/**/*.md", "conformance/*.md", "exercises/**/*.md")
             for p in ROOT.glob(pattern) if not p.name.startswith("draft-")}
    targets = {p: anchors(text) for p, text in pages.items()}
    errors = []
    count = 0
    for path, text in pages.items():
        name = path.relative_to(ROOT)
        text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
        labels = {label.lower() for label in DEFINITION.findall(text)}
        for label in LABEL.findall(text):
            if label.lower() not in labels:
                errors.append(f"{name}: missing link definition [{label}]")
        for url in LINK.findall(text):
            if ":" in url:
                continue
            filename, _, anchor = unquote(url).partition("#")
            target = (path.parent / filename).resolve() if filename else path
            count += 1
            if not target.exists() or (anchor and target in targets and anchor not in targets[target]):
                errors.append(f"{name}: unresolved {url}")
    print(f"{count} local links, {len(errors)} failures")
    for error in errors:
        print(error)
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(check())
