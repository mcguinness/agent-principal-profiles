#!/usr/bin/env python3
"""Check local Markdown links and section coverage in the reader guide indexes."""
from pathlib import Path
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(?:\]\(|^\[[^\]\n]+\]:\s+)([^)\s]+)", re.M)
LABEL = re.compile(r"\]\[([^\]\n]+)\]")
DEFINITION = re.compile(r"^\[([^\]\n]+)\]: ", re.M)
FENCED = re.compile(r"^(```|~~~).*?^\1", re.M | re.S)

GUIDE_INDEXES = {
    "ARCHITECTURE.md": "Explore the architecture",
    "IMPLEMENTERS-GUIDE.md": "Configuration and extensions",
    "PLAYBOOK.md": "Runbooks and procedures",
}
# Match contents bullets, including those with a legacy bookmark before the link.
ENTRY = re.compile(r'^ *[*+-] (?:<a id="[^"]+"></a>)?\[[^\]\n]+\]\((docs/[^)\s]+)\)', re.M)


def heading_id(title):
    return re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def anchors(text):
    ids = set(re.findall(r'<a id="([^"]+)">', text))
    for title in re.findall(r"^#+ (.+)$", text, re.M):
        ids.add(heading_id(title))
    return ids


def missing_entries(index, pages):
    """Find missing level-one and level-two headings in indexed guides."""
    title = GUIDE_INDEXES[index.name]
    section = re.search(rf"^## {re.escape(title)}$", pages[index], re.M)
    if not section:
        yield f"{index.name}: missing guide index '{title}'"
        return
    contents = re.split(r"^#{1,2} ", pages[index][section.end():], maxsplit=1, flags=re.M)[0]
    listed = {}
    for url in ENTRY.findall(contents):
        filename, _, fragment = unquote(url).partition("#")
        listed.setdefault(filename, set()).add(fragment)

    for filename, fragments in listed.items():
        guide = ROOT / filename
        if guide not in pages:
            continue  # The ordinary link check reports missing files.
        headings = re.findall(r"^#{1,2} (.+)$", pages[guide], re.M)
        for position, title in enumerate(headings):
            if position == 0 and "" in fragments:
                continue  # A link to the page covers its title.
            anchor = heading_id(title)
            if anchor not in fragments:
                yield f"{index.name}: missing index entry for {filename}#{anchor}"


def check():
    pages = {p.resolve(): FENCED.sub("", p.read_text(encoding="utf-8"))
             for pattern in ("*.md", "docs/**/*.md", "conformance/*.md", "exercises/**/*.md")
             for p in ROOT.glob(pattern) if not p.name.startswith("draft-")}
    targets = {p: anchors(text) for p, text in pages.items()}
    errors = []
    count = 0
    for path, text in pages.items():
        name = path.relative_to(ROOT)
        if name.as_posix() in GUIDE_INDEXES:
            errors.extend(missing_entries(path, pages))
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
