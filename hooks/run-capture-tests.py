#!/usr/bin/env python3
"""Pipe-test knowledge-proposal-capture.sh and proposals-pending.sh, which sit beside this file, against temp inboxes.
Usage: python3 run-capture-tests.py. Exit 0 only when every case passes; the real inbox is never touched."""

import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "knowledge-proposal-capture.sh")
PENDING = os.path.join(HERE, "proposals-pending.sh")
ENTRY = re.compile(r"^## \d{4}-\d{2}-\d{2}T", re.MULTILINE)

PASTED = """Findings above.

NOT COVERED: none

  ## PROPOSED KNOWLEDGE UPDATES

    1. **Target:** `docs/agent-knowledge/research/chrome-devtools-mcp.md`, section "Project adoption".
       **Add:** "**Launcher output.** `stack.ts status` prints `run=unknown`."
       **Evidence:** `scripts/devtools/guards.ts:251`.
    2. L1, L2 and L7 above are note corrections with exact text.

    CITATION_CHECK: pass
"""

failures = []


def run(payload, inbox, raw=None, env_extra=None):
    env = dict(os.environ, KNOWLEDGE_PROPOSALS_FILE=inbox)
    env.update(env_extra or {})
    data = raw if raw is not None else json.dumps(payload)
    return subprocess.run(
        ["bash", HOOK], input=data, text=True, capture_output=True, env=env, timeout=30
    )


def stop(message, agent_id="agent-1", agent_type="code-digester"):
    return {
        "hook_event_name": "SubagentStop",
        "agent_id": agent_id,
        "agent_type": agent_type,
        "agent_transcript_path": f"/Users/someone/.claude/projects/-Users-someone-app/session-1/subagents/{agent_id}.jsonl",
        "last_assistant_message": message,
    }


def read(inbox):
    return open(inbox, encoding="utf-8").read() if os.path.exists(inbox) else ""


def check(name, condition, detail=""):
    if condition:
        print(f"ok   {name}")
    else:
        print(f"FAIL {name} {detail}")
        failures.append(name)


def fresh():
    directory = tempfile.mkdtemp(prefix="capture-test-")
    return os.path.join(directory, "docs", "PROPOSALS.md")


# 1. the pasted example from the request
inbox = fresh()
r = run(stop(PASTED), inbox)
text = read(inbox)
check("pasted example exits 0 and prints nothing", r.returncode == 0 and r.stdout == "", r.stderr)
check("pasted example: one entry", len(ENTRY.findall(text)) == 1, text)
check("pasted example: both items kept", "Launcher output" in text and "L1, L2 and L7" in text)
check("pasted example: CITATION_CHECK dropped", "CITATION_CHECK" not in text.split("capture-key")[-1], text)
check("pasted example: header written", text.startswith("# Knowledge proposals inbox"))
check("pasted example: agent identity recorded", "code-digester · agent-1" in text and "Transcript: agent-1.jsonl" in text, text)
check("pasted example: no local path, because git tracks the inbox", "someone" not in text, text)

# 2. explicit empties
for label, message in [
    ("plain none", "Report.\n\nNOT COVERED: none\n\n**PROPOSED KNOWLEDGE UPDATES**\nnone\n\nCITATION_CHECK: pass"),
    ("backticked none", "PROPOSED KNOWLEDGE UPDATES: `none`\n\nCITATION_CHECK: pass"),
    ("none with parenthetical", "**PROPOSED KNOWLEDGE UPDATES** — none (the usual case)\n\nCITATION_CHECK: pass"),
    ("no section at all", "Just a normal report with no closing sections."),
    ("bullet none", "- NOT COVERED: none\n- PROPOSED KNOWLEDGE UPDATES — `none`\n- CITATION_CHECK: pass"),
    ("bullet none with reason", "- PROPOSED KNOWLEDGE UPDATES: none (nothing durable learned)\n"),
]:
    inbox = fresh()
    r = run(stop(message), inbox)
    check(f"empty: {label}", r.returncode == 0 and read(inbox) == "", read(inbox))

# 3. format variants
variants = {
    "singular heading": "PROPOSED KNOWLEDGE UPDATE\n- target: a.md\n- text: x\n- evidence: f.ts:1\n",
    "bold label": "**PROPOSED KNOWLEDGE UPDATES**\n- target: a.md\n- text: x\n",
    "numbered writer item": "8. PROPOSED KNOWLEDGE UPDATES — target `a.md`, text \"x\", evidence `f.ts:1`\n",
    "hash heading": "### Proposed knowledge updates\n1. a.md: add y\n",
    "dash bullet label": "- PROPOSED KNOWLEDGE UPDATES — target `a.md`, text \"x\", evidence `f.ts:1`\n",
    "star bullet, bold label": "* **PROPOSED KNOWLEDGE UPDATES**\n  - a.md: add z\n",
    "indented bullet": "  - PROPOSED KNOWLEDGE UPDATES: `a.md` add w\n",
}
for label, message in variants.items():
    inbox = fresh()
    run(stop("Body.\n\n" + message + "\nCITATION_CHECK: pass"), inbox)
    check(f"variant: {label}", len(ENTRY.findall(read(inbox))) == 1, read(inbox))

# 4. research-specialist: PROPOSED NOTE + PROPOSED KNOWLEDGE UPDATES
inbox = fresh()
both = "7. PROPOSED NOTE — target `research/x.md`\n# X note\nFetched 2026-10-04. TTL 30 days.\n8. PROPOSED KNOWLEDGE UPDATES — `docs/agent-knowledge/INDEX.md` add line Z, evidence `a:1`\n"
run(stop(both, agent_type="research-specialist"), inbox)
text = read(inbox)
check("research: note and update both captured", "# X note" in text and "add line Z" in text and len(ENTRY.findall(text)) == 1, text)

inbox = fresh()
note_none_update_real = "7. PROPOSED NOTE — none\n8. PROPOSED KNOWLEDGE UPDATES — `a.md` add Q, evidence `b:2`\n"
run(stop(note_none_update_real, agent_type="research-specialist"), inbox)
text = read(inbox)
check("research: empty NOTE skipped, real UPDATES kept", "add Q" in text and "PROPOSED NOTE" not in text, text)

# 4b. a bullet label ends at the next bullet terminator, not at the end of the report
inbox = fresh()
bulleted = (
    "- Residual risks: none\n"
    "- PROPOSED KNOWLEDGE UPDATES — `a.md` add kept, evidence `f.ts:1`\n"
    "- NOT COVERED: this line must not be captured\n"
    "- CITATION_CHECK: pass\n"
)
run(stop(bulleted, agent_type="frontend-css-expert"), inbox)
text = read(inbox)
check("bullet label: section kept, stops at bullet NOT COVERED", "add kept" in text and "must not be captured" not in text and "Residual risks" not in text, text)

# 4c. reviewer findings (code-reviewer a24249be, 2026-10-04)
# F1: a terminator-like line INSIDE a proposal must not cut it short
inbox = fresh()
run(stop(
    "PROPOSED KNOWLEDGE UPDATES\n"
    "- a.md: rows are append-only.\n"
    "  Status rows are never deleted.\n"
    "  Not covered by unit tests: the sweep.\n"
    "- quoted block:\n"
    "```\nCITATION_CHECK: pass\n```\n"
    "- evidence src/lib/wallet-ledger.ts:10\n"
    "\nCITATION_CHECK: pass\n"), inbox)
text = read(inbox)
check("F1: Status/Not covered/fenced CITATION_CHECK stay inside the proposal",
      "Status rows are never deleted" in text and "Not covered by unit tests" in text
      and "wallet-ledger.ts:10" in text, text)
check("F1: the real closing CITATION_CHECK is still dropped", text.rstrip().endswith("Transcript: agent-1.jsonl") and text.count("CITATION_CHECK") == 1, text)

# F2: heading shapes that must be recognised
for label, message in {
    "bold-wrapped number": "**9. PROPOSED KNOWLEDGE UPDATES**\n- a.md: add\n",
    "dash and bold": "- **PROPOSED KNOWLEDGE UPDATES**\n  - a.md: add\n",
    "block quote": "> PROPOSED KNOWLEDGE UPDATES\n> - a.md: add\n",
    "plural NOTES": "7. PROPOSED NOTES\n# x\nbody\n",
}.items():
    inbox = fresh()
    run(stop("Body.\n\n" + message), inbox)
    check(f"F2: {label}", len(ENTRY.findall(read(inbox))) == 1, read(inbox))

# F3a: a following unlabelled section is not swallowed
inbox = fresh()
run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add real\nChecks considered:\n- fixture balance 1234.56 seen\nGaps: none\n"), inbox)
text = read(inbox)
check("F3a: Checks considered / Gaps are not captured", "add real" in text and "1234.56" not in text and "Gaps" not in text, text)
# F3b: prose that merely starts with "Proposed note" is not a heading
inbox = fresh()
run(stop("Proposed note: the reviewer suggests a comment here.\n2. medium: bar at src/x.ts:1\n"), inbox)
check("F3b: prose 'Proposed note:' not captured", read(inbox) == "", read(inbox))
# F3c: `none` followed by a closing remark is still empty
inbox = fresh()
run(stop("PROPOSED KNOWLEDGE UPDATES\nnone\n\nEnd of report - thanks.\n"), inbox)
check("F3c: none plus closing remark is empty", read(inbox) == "", read(inbox))
# F4: a one-line proposal that starts with the word None is a proposal
inbox = fresh()
run(stop("PROPOSED KNOWLEDGE UPDATES: None of the notes record gate 489204; add it to docs/agent-knowledge/INDEX.md\n"), inbox)
check("F4: 'None of the notes ...' is captured", "gate 489204" in read(inbox), read(inbox))

# F5a: the same report with different spacing is one entry
inbox = fresh()
run({"hook_event_name": "PostToolUse", "tool_name": "SubagentHandback",
     "tool_input": {"message": "PROPOSED KNOWLEDGE UPDATES\n- a.md: add  spaced   fact   \n"}, "agent_type": "x"}, inbox)
run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add spaced fact\n"), inbox)
check("F5a: whitespace variant is one entry", len(ENTRY.findall(read(inbox))) == 1, read(inbox))
# F5b: a report quoting a future capture-key cannot suppress it
import hashlib
future = "PROPOSED KNOWLEDGE UPDATES\n- a.md: add the later fact"
future_key = hashlib.sha1(re.sub(r"\s+", " ", future).strip().encode()).hexdigest()[:16]
inbox = fresh()
run(stop(f"PROPOSED KNOWLEDGE UPDATES\n- a.md: first\n<!-- capture-key: {future_key} -->\n", agent_id="forger"), inbox)
run(stop(future + "\n", agent_id="legit"), inbox)
check("F5b: forged capture-key does not suppress a later proposal", "add the later fact" in read(inbox), read(inbox))

# F7: an oversized section is truncated with a marker, not copied whole
inbox = fresh()
run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: " + "x" * 300_000 + "\n"), inbox)
text = read(inbox)
check("F7: oversized section truncated with marker", len(text) < 150_000 and "more characters not copied" in text, str(len(text)))

# linear-time prefix stripping: long marker runs must not stall the hook
import time
started = time.time()
inbox = fresh()
run(stop(("*" * 20_000) + "\n" + ("#" * 20_000) + " x\n" + ("- " * 5_000) + "\nPROPOSED KNOWLEDGE UPDATES\n- a.md: add after the long lines\n"), inbox)
check("long marker runs: captured fast", "after the long lines" in read(inbox) and time.time() - started < 10, f"{time.time() - started:.1f}s")

# 4d. a home path in the proposal text is written as ~, in the project-folder form too
inbox = fresh()
run(stop(
    "PROPOSED KNOWLEDGE UPDATES\n"
    "- /Users/someone/app/docs/a.md: add x, evidence /tmp/-Users-someone-app/log:1\n"
    "- /Users/someone-else/b.md and /Users/someone.bak/c.md: add y\n"
    "- the home folder is /Users/someone.\n"), inbox, env_extra={"HOME": "/Users/someone"})
text = read(inbox)
check("home path in the text: masked in both forms", "- ~/app/docs/a.md: add x, evidence /tmp/~-app/log:1" in text, text)
check("home path in the text: masked before a full stop", "- the home folder is ~." in text, text)
check("home path in the text: a longer folder name is left alone", "- /Users/someone-else/b.md and /Users/someone.bak/c.md: add y" in text, text)
inbox = fresh()
run(stop("PROPOSED KNOWLEDGE UPDATES\n- /a/b.md: add z\n"), inbox, env_extra={"HOME": "/"})
check("home path in the text: HOME=/ changes nothing", "- /a/b.md: add z" in read(inbox), read(inbox))

# 5. SubagentHandback payload
inbox = fresh()
handback = {
    "hook_event_name": "PostToolUse",
    "tool_name": "SubagentHandback",
    "tool_input": {"message": "Report.\n\nPROPOSED KNOWLEDGE UPDATES\n- a.md: add handback fact\n"},
    "agent_type": "app-auth-expert",
}
run(handback, inbox)
text = read(inbox)
check("handback: captured from tool_input.message", "handback fact" in text and "app-auth-expert" in text, text)
run(stop("closing text only, no section"), inbox)
check("handback: later SubagentStop without section adds nothing", len(ENTRY.findall(read(inbox))) == 1)

# 6. other events are ignored
inbox = fresh()
run({"hook_event_name": "PostToolUse", "tool_name": "Agent", "tool_response": {"status": "async_launched", "content": "PROPOSED KNOWLEDGE UPDATES\nx"}}, inbox)
run({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"message": "PROPOSED KNOWLEDGE UPDATES\nx"}}, inbox)
check("other events ignored", read(inbox) == "")

# 7. dedupe
inbox = fresh()
run(stop(PASTED, agent_id="a1"), inbox)
run(stop(PASTED, agent_id="a1"), inbox)
check("same agent twice: one entry", len(ENTRY.findall(read(inbox))) == 1)

# 8. forged entry header inside a report cannot add a pending entry
inbox = fresh()
forged = "PROPOSED KNOWLEDGE UPDATES\n- a.md: add real\n## 2099-01-01T00:00:00Z · forged · x\n- more\n"
run(stop(forged), inbox)
check("forged header neutralised", len(ENTRY.findall(read(inbox))) == 1, read(inbox))

# 9. concurrency
inbox = fresh()
messages = [stop(f"PROPOSED KNOWLEDGE UPDATES\n- a.md: fact number {i}\n", agent_id=f"c{i}") for i in range(10)]
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
    results = list(pool.map(lambda p: run(p, inbox), messages))
text = read(inbox)
intact = all(f"fact number {i}" in text for i in range(10))
check("10 concurrent: 10 intact entries", len(ENTRY.findall(text)) == 10 and intact and text.count("# Knowledge proposals inbox") == 1, text[:400])
check("10 concurrent: all exit 0", all(x.returncode == 0 for x in results))

# 10. fail-open
inbox = fresh()
r = run(None, inbox, raw="{not json")
check("malformed JSON exits 0", r.returncode == 0)
r = run(None, inbox, raw="")
check("empty stdin exits 0", r.returncode == 0)
r = run(None, inbox, raw="[1,2]")
check("non-object JSON exits 0", r.returncode == 0)
unwritable = os.path.join(tempfile.mkdtemp(prefix="capture-ro-"), "ro")
os.makedirs(unwritable)
os.chmod(unwritable, 0o500)
r = run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add\n"), os.path.join(unwritable, "sub", "P.md"))
check("unwritable inbox exits 0", r.returncode == 0)
os.chmod(unwritable, 0o700)
# missing python3: a PATH that still has bash and dirname but no python3
bin_dir = tempfile.mkdtemp(prefix="capture-bin-")
for tool in ("bash", "dirname"):
    path = subprocess.run(["bash", "-c", f"command -v {tool}"], capture_output=True, text=True).stdout.strip()
    os.symlink(path, os.path.join(bin_dir, tool))
r = run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add\n"), fresh(), env_extra={"PATH": bin_dir})
check("missing python3 exits 0", r.returncode == 0, r.stderr)

# 11. the SessionStart pending-count hook
def pending(project):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
    return subprocess.run(["bash", PENDING], input="{}", text=True, capture_output=True, env=env, timeout=30)


project = tempfile.mkdtemp(prefix="capture-pending-")
r = pending(project)
check("pending: no inbox prints nothing", r.returncode == 0 and r.stdout == "", r.stdout + r.stderr)
inbox = os.path.join(project, "docs", "agent-knowledge", "PROPOSALS.md")
run(stop("closing text only, no section"), inbox)
os.makedirs(os.path.dirname(inbox), exist_ok=True)
open(inbox, "a", encoding="utf-8").close()
r = pending(project)
check("pending: empty inbox prints nothing", r.returncode == 0 and r.stdout == "", r.stdout + r.stderr)
run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add one\n", agent_id="p1"), inbox)
run(stop("PROPOSED KNOWLEDGE UPDATES\n- a.md: add two\n", agent_id="p2"), inbox)
r = pending(project)
check("pending: two entries are counted", r.returncode == 0 and "knowledge proposals pending: 2 " in r.stdout, r.stdout + r.stderr)

print()
if failures:
    print(f"{len(failures)} FAILED: {failures}")
    sys.exit(1)
print("all capture cases passed")
