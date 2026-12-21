#!/usr/bin/env python3
"""Check the glossary: each path after Where:/Here: exists, and each name in parentheses after it is in that file.
Usage: check-glossary.py <repo-root> [<glossary index path, default docs/agent-knowledge/glossary.md>]"""
import glob
import os
import re
import sys

root = sys.argv[1] if len(sys.argv) > 1 else "."
index_rel = sys.argv[2] if len(sys.argv) > 2 else "docs/agent-knowledge/glossary.md"
index = os.path.join(root, index_rel)
if not os.path.isfile(index):
    print(f"no glossary at {index_rel}")
    sys.exit(1)
files = [index] + sorted(glob.glob(os.path.join(index[:-3], "*.md")))

DATE_RE = re.compile(r" \(\d{4}-\d{2}-\d{2}\)$")
TOKEN_RE = re.compile(r"`([^`]+)`")
EXT_RE = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs|json|ya?ml|md|sql|css|sh|py|toml|go|rs|rb|java|kt|swift|php|cs)$")
MAX_MEANING_WORDS = 34


def is_path(tok):
    # A leading slash is a URL route or a slash command, never a repo path.
    if " " in tok or tok.startswith("/"):
        return False
    # The last test admits a root file with no listed extension, such as Dockerfile.
    return "/" in tok or bool(EXT_RE.search(tok)) or os.path.isfile(os.path.join(root, tok))


def resolve(tok):
    p = os.path.join(root, tok)
    if os.path.exists(p):
        return p
    hits = glob.glob(p) if any(c in tok for c in "*?") else []
    return hits[0] if hits else None


problems = []
stats = {}
total = 0
for f in files:
    rel = os.path.relpath(f, root)
    section = None
    counts = {}
    with open(f, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    for n, line in enumerate(lines, 1):
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section in (None, "Entry shapes", "Areas") or not line.startswith("- "):
            continue
        if not (line.startswith("- **") or line.startswith('- "')):
            problems.append(f"{rel}:{n}: entry starts with neither **term** nor a quoted phrase")
            continue
        counts[section] = counts.get(section, 0) + 1
        total += 1
        if not DATE_RE.search(line):
            problems.append(f"{rel}:{n}: no trailing (YYYY-MM-DD)")
        body = DATE_RE.sub("", line)
        m = re.search(r"\b(Where|Here):", body)
        meaning = body[: m.start()] if m else body
        words = len(re.sub(r"[`*]", "", meaning.split("—", 1)[-1]).split())
        if words > MAX_MEANING_WORDS:
            problems.append(f"{rel}:{n}: plain meaning is {words} words")
        if section in ("Project names", "Engineering terms") and not m:
            problems.append(f"{rel}:{n}: no Where:/Here: part")
        if not m:
            continue
        seg = body[m.end():]
        pos = 0
        last_path = None
        found_path = False
        inside = False
        for t in TOKEN_RE.finditer(seg):
            tok = t.group(1)
            between = seg[pos:t.start()]
            pos = t.end()
            if is_path(tok):
                found_path = True
                inside = False
                # A placeholder path such as docs/runs/<slug>/ can't be checked.
                if any(c in tok for c in "<>{}$"):
                    last_path = None
                    continue
                last_path = resolve(tok)
                if not last_path:
                    problems.append(f"{rel}:{n}: path not found: {tok}")
                continue
            # Names joined by "and" count only inside an open bracket; a bare comma always counts.
            joined = between.strip()
            inside = between.rstrip().endswith("(") or joined == "," or (inside and joined in ("and", ", and"))
            if last_path and inside and os.path.isfile(last_path):
                with open(last_path, encoding="utf-8", errors="replace") as sf:
                    if tok not in sf.read():
                        problems.append(f"{rel}:{n}: `{tok}` not in {os.path.relpath(last_path, root)}")
        if not found_path:
            problems.append(f"{rel}:{n}: no path after Where:/Here:")
    stats[rel] = (len(lines), counts)

for rel, (nlines, counts) in stats.items():
    print(f"{nlines:4d} lines  {rel}  {counts}")
print(f"entries: {total}")
print(f"problems: {len(problems)}")
for p in problems:
    print("  " + p)
sys.exit(1 if problems else 0)
