#!/usr/bin/env python3
"""Check that references to sections of the family's drafts still resolve.

The build checks a draft's own {{anchor}} cross-references, and
tools/check_citations.py checks pinned sections of external
specifications. Neither sees these, which break silently when a section
is renamed or moved:

1. Quoted titles. A draft names a section of another family draft by
   title: `"Grant Protection" in {{FEDERATION}}`. Where the reference
   names a draft in this repository, the title must be one of its
   headings; other quoted titles are counted, not checked. A quoted
   title that is not itself followed by the reference, as in `"A" and "B"
   in {{FEDERATION}}` or `{{FEDERATION}} ..., in "A" and "B"
   respectively`, is checked against the one family draft its sentence
   cites, if it reads as a title (capitalized words, with short joining
   words such as "and" or "of").
2. Conformance sources. The source of each case in conformance/suite.py,
   and each source cell in conformance/*.md, names sections after a document prefix:
   `core: Common Grant Validation (Grant replay); oversight: ...`. Each
   named section must be a complete heading of that document, the part
   of one before a comma (`Common Grant Claims` for `Common Grant Claims,
   Lifetime, and Response`), or a complete heading followed by a comma
   and a detail (`Self-Acting Redemption: WAG, step 1`); a parenthetical
   detail is ignored. Segments citing another specification (an RFC, or a
   numbered section of a dependency) and segments under a prefix for a
   document other than a draft (PLAYBOOK) are not checked.
3. Links. Repository documents link to the published drafts as
   `https://mcguinness.github.io/agent-principal-profiles/DRAFT.html#ANCHOR`.
   DRAFT.md must exist and define ANCHOR, as `{#ANCHOR}`, as the
   identifier generated for a heading without one, or in a block
   attribute list (`{: #ANCHOR title="..."}`) on a figure or table.
4. Comment citations. Comments and docstrings in conformance/*.py cite
   sections in parentheses after a document prefix, as the conformance
   sources do: `(core: Redemption Checks, step 3, Grant replay)`. They are
   checked as conformance sources, with consecutive comment lines joined
   so that a title wrapped across lines is read whole.

Usage: python3 tools/check_family_refs.py
Exits 1 if any reference does not resolve.
"""
import ast
import glob
import io
import os
import re
import sys
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://mcguinness.github.io/agent-principal-profiles/"
PREFIXES = {
    "core": "draft-mcguinness-oauth-governed-agent-federation.md",
    "oversight": "draft-mcguinness-oauth-governed-agent-oversight.md",
    "lifecycle": "draft-mcguinness-oauth-governed-agent-lifecycle.md",
    "continuation": "draft-mcguinness-oauth-governed-agent-continuation.md",
    "inputs": "draft-mcguinness-oauth-governed-agent-inputs.md",
    "PLAYBOOK": None,   # a repository document, not a draft: not checked
}
PREFIX = re.compile(r"^(%s):\s*(.*)$" % "|".join(PREFIXES), re.S)
EXTERNAL = re.compile(r"^(RFC \d|[A-Z][A-Za-z0-9 .-]*?\bSections? \d)")
QUOTED = re.compile(r'"([^"\n]+(?:\n[^"\n]+)*)"\s+in\s+\{\{([A-Z][A-Z0-9-]+)\}\}')
LINK = re.compile(re.escape(SITE) + r"(draft-[a-z0-9-]+)\.html(?:#([A-Za-z0-9_.-]+))?")
FENCE = re.compile(r"^(~~~|```)")
HEADING = re.compile(r"^#+\s+(.+?)\s*$")
ANCHOR = re.compile(r"\s*\{#([A-Za-z0-9_-]+)\}\s*$")
BLOCK_ATTRS = re.compile(r"\{:((?:[^}\"']|\"[^\"]*\"|'[^']*')*)\}")
QUOTED_VALUE = re.compile(r"\"[^\"]*\"|'[^']*'")
ID_ATTR = re.compile(r"(?<![\w-])#([A-Za-z0-9_-]+)")
FAMILY_REF = re.compile(r"\{\{([A-Z][A-Z0-9-]+)\}\}")
LOOSE_QUOTE = re.compile(r'"([^"]+)"(\s+in\s+\{\{[A-Z][A-Z0-9-]+\}\})?')
TITLE = re.compile(r"^[A-Z][\w'’:-]*(?:,? (?:[A-Z][\w'’:-]*|and|or|of|the|a|an|at|to|for|"
                   r"with|by|in|on|from))+$")
PAREN = re.compile(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)")


def block_ids(line):
    """The `#id` attributes of block attribute lists on a line, ignoring a
    `#` inside a quoted value such as `title="Figure #1"`."""
    return [i for attrs in BLOCK_ATTRS.findall(line)
            for i in ID_ATTR.findall(QUOTED_VALUE.sub("", attrs))]

_cache = {}


def norm(text):
    return " ".join(text.split())


def slug(title):
    """The identifier generated for a heading without an explicit anchor."""
    s = re.sub(r"[^a-z0-9 _-]", "", title.lower())
    return re.sub(r"\s+", "-", s.strip())


def parse(path):
    """(headings, anchors) of a draft's body, read once per run."""
    if path not in _cache:
        _cache[path] = parse_text(open(os.path.join(ROOT, path), encoding="utf-8").read())
    return _cache[path]


def parse_text(text):
    """(headings, anchors) of a draft's body, ignoring fenced blocks.

    Anchors are a heading's `{#anchor}` or generated identifier, an inline
    `{#anchor}`, and the `#anchor` of a block attribute list such as
    `{: #overview-figure title="..."}` after a figure or table.
    """
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith("--- abstract")), 0)
    headings, anchors, fence = [], set(), None
    for line in lines[start:]:
        m = FENCE.match(line)
        if fence:
            if line.startswith(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        h = HEADING.match(line)
        if not h:
            anchors.update(re.findall(r"\{#([A-Za-z0-9_-]+)\}", line))
            anchors.update(block_ids(line))
            continue
        title, a = h.group(1), ANCHOR.search(h.group(1))
        if a:
            anchors.add(a.group(1))
            title = title[:a.start()]
        else:
            anchors.add(slug(title))
        headings.append(norm(title))
    return headings, anchors


def family_references(text):
    """Reference name -> local draft file, from a draft's front matter."""
    head = text.split("--- abstract")[0]
    refs = {}
    for m in re.finditer(r"^  ([A-Z][A-Z0-9-]+):[ \t]*\n((?:    .*\n|      .*\n)+)", head, re.M):
        name = re.search(r"(?:Internet-Draft:\s*|/)(draft-[a-z0-9-]+?)(?:-\d\d)?(?:\.html)?\s*$",
                         m.group(2), re.M)
        if name and os.path.exists(os.path.join(ROOT, name.group(1) + ".md")):
            refs[m.group(1)] = name.group(1) + ".md"
    return refs


def sentences(text):
    """Split flattened text at `.`, `;` or `:` followed by a space and a
    sentence start, outside quoted spans: the colon in a quoted heading such
    as "Self-Acting Issuance: WAG" does not end a sentence."""
    cuts = [m.end() for m in re.finditer(r'[.;:](?=\s+[A-Z{(\"])', text)
            if text[:m.start()].count('"') % 2 == 0]
    return [text[a:b].strip() for a, b in zip([0] + cuts, cuts + [len(text)])]


def loose_titles(body, refs):
    """(reference, title) for each quoted title in a sentence that cites
    exactly one family draft, where the title is not itself followed by
    `in {{REF}}`: `"A" and "B" in {{REF}}` (A), or `{{REF}} ..., in "A" and
    "B" respectively` (both)."""
    for para in re.split(r"\n\s*\n", body):
        flat = re.sub(r"\s+", " ", para)
        for sentence in sentences(flat):
            cited = {r for r in FAMILY_REF.findall(sentence) if r in refs}
            if len(cited) != 1:
                continue
            ref = cited.pop()
            for m in LOOSE_QUOTE.finditer(sentence):
                if not m.group(2) and TITLE.match(m.group(1)):
                    yield ref, m.group(1)


def comment_citations(src):
    """Citations such as `(core: Redemption Checks, step 3)` in the comments
    and docstrings of Python source, with consecutive comment lines joined
    so that a title wrapped across lines is read whole. A parenthetical is
    a citation when any of its top-level segments names a family draft, as
    in `(RFC 6749 Section 3.2; core: Redemption Checks, step 1)`;
    check_source skips the segments that cite another specification."""
    blocks, current, last = [], [], None
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            if last is not None and tok.start[0] != last + 1:
                blocks.append(" ".join(current))
                current = []
            current.append(tok.string.lstrip("#").strip())
            last = tok.start[0]
    if current:
        blocks.append(" ".join(current))
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if doc:
                blocks.append(re.sub(r"\s+", " ", doc))
    for block in blocks:
        for m in PAREN.finditer(block):
            segments = [PREFIX.match(s) for s in split_top(m.group(1))]
            if any(s and PREFIXES[s.group(1)] for s in segments):
                yield m.group(1)


def split_top(text):
    """Split a source on semicolons outside parentheses."""
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [norm(s) for s in out if s.strip()]


def names_heading(segment, headings):
    """Whether a source segment names one of the headings.

    A segment names a heading when, after dropping a trailing parenthetical
    detail, it is the complete title ("Grant Validation (Actor)"), the title
    followed by a comma and a detail ("Self-Acting Redemption: WAG, step 1"),
    or the part of a title before one of its commas ("Common Grant Claims"
    for "Common Grant Claims, Lifetime, and Response"). A heading followed
    by a space is not enough: "Agent Resolution Input Validation" does not
    name "Agent Resolution".
    """
    segment = re.sub(r"\s*\(.*\)\s*$", "", segment).strip()
    if segment in headings:
        return True
    return any(segment.startswith(h + ",") or h.startswith(segment + ",") for h in headings)


def check_source(where, source, failures):
    """Check one source string; return the number of segments checked."""
    doc, checked = None, 0
    for segment in split_top(source):
        m = PREFIX.match(segment)
        if m:
            doc, segment = PREFIXES[m.group(1)], m.group(2)
        if doc is None or EXTERNAL.match(segment):
            continue
        checked += 1
        if not names_heading(segment, parse(doc)[0]):
            failures.append(f"{where}: no heading in {doc} for {segment!r}")
    return checked


def main():
    failures, quoted, skipped, segments, links, loose, comments = [], 0, 0, 0, 0, 0, 0
    drafts = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "draft-*.md")))

    for draft in drafts:
        text = open(os.path.join(ROOT, draft), encoding="utf-8").read()
        refs = family_references(text)
        body = text.split("--- abstract", 1)[-1]
        for m in QUOTED.finditer(body):
            title, ref = norm(m.group(1)), m.group(2)
            if ref not in refs:
                skipped += 1   # a reference to a document outside this repository
                continue
            quoted += 1
            if title not in parse(refs[ref])[0]:
                line = body[:m.start()].count("\n") + text.split("--- abstract")[0].count("\n") + 1
                failures.append(f"{draft}:{line}: no heading {title!r} in {{{{{ref}}}}} "
                                f"({refs[ref]})")
        for ref, title in loose_titles(body, refs):
            loose += 1
            if norm(title) not in parse(refs[ref])[0]:
                at = re.search(r"\s+".join(map(re.escape, ('"' + title).split())), text)
                line = text[:at.start()].count("\n") + 1 if at else "?"
                failures.append(f"{draft}:{line}: no heading {title!r} in {{{{{ref}}}}} "
                                f"({refs[ref]}), quoted in a sentence citing it")

    tree = ast.parse(open(os.path.join(ROOT, "conformance", "suite.py"), encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "case" \
                and len(node.args) >= 4:
            case_id, source = ast.literal_eval(node.args[0]), ast.literal_eval(node.args[3])
            segments += check_source(f"conformance/suite.py: {case_id}", source, failures)
    for path in sorted(glob.glob(os.path.join(ROOT, "conformance", "*.md"))):
        doc = os.path.relpath(path, ROOT)
        for n, line in enumerate(open(os.path.join(ROOT, doc), encoding="utf-8"), 1):
            if not line.startswith("|"):
                continue
            for cell in line.strip().strip("|").split("|"):
                if re.search(r"(^|;)\s*(core|oversight|lifecycle|continuation|inputs):\s", cell):
                    segments += check_source(f"{doc}:{n}", cell, failures)

    for path in sorted(glob.glob(os.path.join(ROOT, "conformance", "*.py"))):
        rel = os.path.relpath(path, ROOT)
        for citation in comment_citations(open(path, encoding="utf-8").read()):
            comments += check_source(f"{rel} (comment)", citation, failures)

    for doc in sorted(glob.glob(os.path.join(ROOT, "*.md")) +
                      glob.glob(os.path.join(ROOT, "docs", "**", "*.md"), recursive=True) +
                      glob.glob(os.path.join(ROOT, "conformance", "*.md"))):
        rel = os.path.relpath(doc, ROOT)
        if os.path.basename(doc).startswith("draft-"):
            continue
        for n, line in enumerate(open(doc, encoding="utf-8"), 1):
            for m in LINK.finditer(line):
                links += 1
                target, anchor = m.group(1) + ".md", m.group(2)
                if not os.path.exists(os.path.join(ROOT, target)):
                    failures.append(f"{rel}:{n}: no draft {target}")
                elif anchor and anchor not in parse(target)[1]:
                    failures.append(f"{rel}:{n}: no anchor #{anchor} in {target}")

    for f in failures:
        print(f)
    print(f"{quoted} quoted section titles ({skipped} in documents outside the repository, "
          f"not checked), {loose} more quoted near a family reference, {segments} conformance "
          f"source sections, {comments} sections cited in conformance comments, {links} links "
          f"to drafts checked; {len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    import check_docs

    family_errors = main()
    guide_errors = check_docs.check()
    sys.exit(family_errors or guide_errors)
