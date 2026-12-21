#!/usr/bin/env python3
"""Hermetic validation of the kit: the base layer's inbox and glossary chains, and the optional browser layer.

Run through tools/validate-kit.sh. Reads the kit and never writes to it: every
mutation and install simulation runs on a copy under a trapped temp directory.
Checks need only python3 and, for the install-command check, jq. Network is used
only with --e2e.

Usage: validate-kit.py [--e2e] [--no-guard] [--no-mutations] [--only CHECK ...]
"""
import argparse
import glob
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("validate-kit: python 3.11 or newer is required (tomllib); found " + sys.version.split()[0])
import tomllib

SERVER = "devtools-local"
READER_TOOLS = ["Read", "Grep", "Glob", "Bash", "Skill", "ToolSearch"]
EXPECTED_ALLOWED_TOOLS = [
    "list_pages", "new_page", "select_page", "close_page", "navigate_page",
    "wait_for", "take_snapshot", "take_screenshot", "click", "hover", "fill",
    "fill_form", "type_text", "press_key", "handle_dialog", "evaluate_script",
    "list_console_messages", "get_console_message", "list_network_requests",
    "get_network_request", "get_css_styles", "emulate", "resize_page",
    "lighthouse_audit", "performance_start_trace", "performance_stop_trace",
    "performance_analyze_insight",
]
PIN_RE = re.compile(r"^chrome-devtools-mcp@(\d+\.\d+\.\d+)\Z")
PATTERN_RE = re.compile(r"^(http://localhost:\d{2,5}/\*|https://localhost:(\d{2,5}|\*)/\*|about\\:blank)\Z")
# Kit-only files under browser/: not installed, so exempt from "installed text" rules.
KIT_ONLY = {"browser/README.md", "browser/PROVENANCE.md", "browser/install-edits.md"}
# Files that may mention the forbidden-to-use user-scope tool prefix in prose.
MENTIONS_USER_SCOPE = {
    "browser/skills/devtools-test/SKILL.md",
    "browser/skills/devtools-test/references/session-quirks.md",
    "browser/knowledge/research/chrome-devtools-mcp.md",
}
TEMPLATE_TOKEN_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
UNUSED_TOOLS = ["upload_file", "drag", "take_heapsnapshot"]
SERVER_TOOLS = set(EXPECTED_ALLOWED_TOOLS) | set(UNUSED_TOOLS)
# The two user-scope browser servers the agent must never reach, and the agent file that names them.
USER_SCOPE_SERVERS = ("mcp__claude-in-chrome", "mcp__chrome-devtools")
AGENT_FILE = "browser/agents/browser-tester.md"
MCP_TOKEN_RE = re.compile(r"mcp__[A-Za-z0-9_*-]*")
ALLOWED_FLAGS = {"-y", "--isolated", "--no-usage-statistics", "--no-performance-crux"}
LINK_RE = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REFDEF_RE = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)>?", re.M)


class Findings:
    def __init__(self):
        self.failed = []   # (check, message)
        self.passed = []   # check names
        self.skipped = []  # (check, reason)

    def fail(self, check, message):
        self.failed.append((check, message))

    def failed_checks(self):
        return {c for c, _ in self.failed}


def read(p):
    return Path(p).read_text(encoding="utf-8")


def files_under(root, sub):
    base = Path(root) / sub
    # Finder and editors drop .DS_Store files; they are never part of the kit.
    return sorted(p for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store")


def rel(kit, p):
    return str(Path(p).relative_to(kit))


def exists_exact(path, root):
    """exists() that also fails on a wrong-case segment below root.

    macOS and Windows file systems answer exists() for `Checks.md` when the file is `checks.md`,
    and the same link breaks on Linux and in an installed Linux project."""
    path, root = Path(os.path.normpath(path)), Path(os.path.normpath(root))
    if not path.exists():
        return False
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        return True
    cur = root
    for seg in parts:
        try:
            if seg not in os.listdir(cur):
                return False
        except OSError:
            return True
        cur = cur / seg
    return True


def is_text(p):
    try:
        Path(p).read_text(encoding="utf-8")
        return True
    except (UnicodeDecodeError, OSError):
        return False


def frontmatter(text):
    """Minimal YAML front matter reader: scalars, inline lists and block lists."""
    if not text.startswith("---\n"):
        return None, {}
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, {}
    fm, quoted, key = {}, {}, None
    for line in text[4:end].split("\n"):
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val == "":
                fm[key] = []
                continue
            if val.startswith("[") and val.endswith("]"):
                fm[key] = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
                continue
            q = len(val) >= 2 and val[0] == val[-1] and val[0] in "'\""
            quoted[key] = q
            fm[key] = val[1:-1] if q else val
            key = None if not isinstance(fm[key], list) else key
            continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and key is not None and isinstance(fm.get(key), list):
            fm[key].append(m.group(1).strip().strip("'\""))
    return fm, quoted


def strip_fences(text):
    """Drop fenced code blocks: any indentation, backtick or tilde, closing fence at least as long."""
    out, fence = [], None
    for line in text.split("\n"):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence is None:
            if m:
                fence = (m.group(1)[0], len(m.group(1)))
            else:
                out.append(line)
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and line.strip() == m.group(1):
            fence = None
    return "\n".join(out)


def added_text(old, new):
    """What an install edit adds: New with the Old text it merely keeps taken out."""
    return new.replace(old, "", 1) if old and old in new else new


def installed_texts(kit):
    """(label, text) for every text that ends up in a project: browser files and the text each edit adds."""
    for p in all_browser_text_files(kit):
        r = rel(kit, p)
        if r not in KIT_ONLY:
            yield r, read(p)
    for eid, _kp, _inst, old, new in parse_edits(kit):
        if new is not None:
            yield f"browser/install-edits.md {eid} (added text)", added_text(old, new)


def mcp_token_problem(tok, where):
    if tok in ("mcp__", f"mcp__{SERVER}", f"mcp__{SERVER}__", f"mcp__{SERVER}__*"):
        return None
    prefix = f"mcp__{SERVER}__"
    if tok.startswith(prefix) and tok[len(prefix):] in SERVER_TOOLS:
        return None
    user_scope = any(tok == p or tok.startswith(p + "__") for p in USER_SCOPE_SERVERS)
    if user_scope and where in MENTIONS_USER_SCOPE:
        return None
    # The agent's disallowedTools line names the two user-scope servers, server-level only.
    if tok in USER_SCOPE_SERVERS and where == AGENT_FILE:
        return None
    return f"MCP name {tok} is not the pinned server or one of its tools"


def all_browser_text_files(kit):
    return [p for p in files_under(kit, "browser") if is_text(p)]


# ---------------------------------------------------------------- checks

def check_json(kit, f):
    for r in ["browser/mcp/mcp.json.snippet", "browser/mcp/settings-snippet.json", "hooks/settings-snippet.json",
              "hooks/proposals-settings-snippet.json"]:
        try:
            json.loads(read(kit / r))
        except Exception as e:  # noqa: BLE001
            f.fail("json", f"{r}: {e}")


def check_toml(kit, f):
    agent = kit / "browser/codex/agents/browser-tester.toml"
    try:
        d = tomllib.loads(read(agent))
    except Exception as e:  # noqa: BLE001
        f.fail("toml", f"{rel(kit, agent)}: {e}")
        return
    for k in ["name", "description", "model", "model_reasoning_effort", "sandbox_mode", "developer_instructions"]:
        if not d.get(k):
            f.fail("toml", f"browser-tester.toml: missing {k}")
    if d.get("name") != agent.stem:
        f.fail("toml", "browser-tester.toml: name does not match the filename")
    if d.get("sandbox_mode") != "read-only":
        f.fail("toml", "browser-tester.toml: sandbox_mode must be read-only")
    if "mcp_servers" in d:
        f.fail("toml", "browser-tester.toml: carries an mcp_servers table; the server comes from the Codex config")
    try:
        tomllib.loads(read(kit / "browser/codex/mcp/config-snippet.toml"))
    except Exception as e:  # noqa: BLE001
        f.fail("toml", f"config-snippet.toml: {e}")


def check_mcp(kit, f):
    try:
        d = json.loads(read(kit / "browser/mcp/mcp.json.snippet"))
    except Exception:  # noqa: BLE001
        return  # reported by the json check
    servers = d.get("mcpServers", {})
    if list(servers) != [SERVER]:
        f.fail("mcp-single", f"mcp.json.snippet must define exactly one server, {SERVER}; found {list(servers)}")
    s = servers.get(SERVER, {})
    args = s.get("args", [])
    if s.get("type") != "stdio" or s.get("command") != "npx":
        f.fail("mcp-pin", "server must be type stdio with command npx")
    pins = [a for a in args if isinstance(a, str) and a.startswith("chrome-devtools-mcp")]
    if len(pins) != 1 or not PIN_RE.match(pins[0]):
        f.fail("mcp-pin", f"need exactly one exact chrome-devtools-mcp@X.Y.Z argument; found {pins}")
    for flag in ("--isolated", "--no-usage-statistics", "--no-performance-crux"):
        if args.count(flag) != 1:
            f.fail("mcp-flags", f"{flag} must appear exactly once")
    # The argument list is closed: a flag the server accepts that is not listed here (a remote debugging
    # URL, a user data dir, an auto-connect, the `--flag=value` forms) could attach to a real browser or
    # widen the allowlist, so anything outside the set is a failure.
    pats, i = [], 0
    while i < len(args):
        a = args[i]
        if a == "--allowed-url-pattern":
            if i + 1 >= len(args):
                f.fail("mcp-allowlist", "--allowed-url-pattern with no value")
            else:
                pats.append(args[i + 1])
            i += 2
            continue
        if not isinstance(a, str):
            f.fail("mcp-args", f"non-string argument {a!r}")
        elif a.startswith("-"):
            if a not in ALLOWED_FLAGS:
                f.fail("mcp-args", f"argument {a!r} is outside the closed set {sorted(ALLOWED_FLAGS | {'--allowed-url-pattern'})}")
        elif not PIN_RE.match(a):
            f.fail("mcp-args", f"unexpected argument {a!r}")
        i += 1
    for p in pats:
        if not PATTERN_RE.match(p):
            f.fail("mcp-allowlist", f"allowlist entry {p!r} is not an exact-port http origin, an https localhost origin or about\\:blank")
    if "about\\:blank" not in pats:
        f.fail("mcp-allowlist", "the allowlist must contain about\\:blank (colon escaped)")
    if not any(p.startswith("http") for p in pats):
        f.fail("mcp-allowlist", "the allowlist needs at least one app origin")
    if "about\\\\:blank" not in read(kit / "browser/mcp/mcp.json.snippet"):
        f.fail("mcp-allowlist", "mcp.json.snippet must spell the escape as about\\\\:blank in JSON")
    if s.get("env", {}).get("CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS") != "1":
        f.fail("mcp-flags", "env CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS must be \"1\"")
    # Codex entry must mirror the Claude one.
    try:
        t = tomllib.loads(read(kit / "browser/codex/mcp/config-snippet.toml"))
        cs = t.get("mcp_servers", {})
        if list(cs) != [SERVER]:
            f.fail("mcp-codex-parity", f"config-snippet.toml must define exactly {SERVER}; found {list(cs)}")
        else:
            if cs[SERVER].get("args") != args:
                f.fail("mcp-codex-parity", "config-snippet.toml args differ from mcp.json.snippet")
            if cs[SERVER].get("env") != s.get("env"):
                f.fail("mcp-codex-parity", "config-snippet.toml env differs from mcp.json.snippet")
            if cs[SERVER].get("command") != "npx":
                f.fail("mcp-codex-parity", "config-snippet.toml command must be npx")
    except Exception:  # noqa: BLE001
        pass  # reported by the toml check
    # One version everywhere.
    pin_version = PIN_RE.match(pins[0]).group(1) if len(pins) == 1 and PIN_RE.match(pins[0]) else None
    seen = {}
    for p in all_browser_text_files(kit):
        for v in re.findall(r"chrome-devtools-mcp@(\d+\.\d+\.\d+)", read(p)):
            seen.setdefault(v, []).append(rel(kit, p))
    if pin_version and set(seen) - {pin_version}:
        other = {v: ps for v, ps in seen.items() if v != pin_version}
        f.fail("mcp-pin", f"other chrome-devtools-mcp versions mentioned (pin is {pin_version}): {other}")
    if pin_version and pin_version not in read(kit / "browser/PROVENANCE.md"):
        f.fail("mcp-pin", "PROVENANCE.md does not record the pinned version")


def check_settings(kit, f):
    try:
        d = json.loads(read(kit / "browser/mcp/settings-snippet.json"))
    except Exception:  # noqa: BLE001
        return
    want = {"permissions": {"allow": [f"mcp__{SERVER}"], "deny": [f"mcp__{SERVER}__{t}" for t in UNUSED_TOOLS]}}
    if d != want:
        f.fail("settings-snippet", f"settings snippet must allow exactly mcp__{SERVER} and deny exactly its unused tools {UNUSED_TOOLS}; found {d}")


def check_agents(kit, f):
    p = kit / "browser/agents/browser-tester.md"
    fm, quoted = frontmatter(read(p))
    if fm is None:
        f.fail("agent-frontmatter", "browser-tester.md has no front matter")
        return
    for k in ["name", "description", "model", "effort", "tools", "skills", "color"]:
        if k not in fm or fm[k] in ("", []):
            f.fail("agent-frontmatter", f"browser-tester.md: missing {k}")
    for k in ["memory", "maxTurns"]:
        if k in fm:
            f.fail("agent-frontmatter", f"browser-tester.md: {k} must not be set")
    # A server-level tools: pin plus a project-wide allow grants every tool of the server, so the
    # two user-scope browser servers must be denied in the agent itself (a ToolSearch could load them).
    denied_servers = [t.strip() for t in str(fm.get("disallowedTools", "")).split(",") if t.strip()]
    if denied_servers != list(USER_SCOPE_SERVERS):
        f.fail("agent-tools", f"disallowedTools must be exactly {', '.join(USER_SCOPE_SERVERS)}; found {', '.join(denied_servers) or 'none'}")
    if fm.get("name") != p.stem:
        f.fail("agent-frontmatter", "name does not match the filename")
    if (fm.get("model"), fm.get("effort")) != ("sonnet", "high"):
        f.fail("agent-frontmatter", f"tier must be sonnet/high; found {fm.get('model')}/{fm.get('effort')}")
    tools = [t.strip() for t in str(fm.get("tools", "")).split(",") if t.strip()]
    want = READER_TOOLS + [f"mcp__{SERVER}"]
    if tools != want:
        f.fail("agent-tools", f"tools must be exactly {', '.join(want)}; found {', '.join(tools)}")
    if not isinstance(fm.get("skills"), list) or not {"house-agent-contract", "devtools-test"} <= set(fm["skills"]):
        f.fail("agent-frontmatter", "skills must list house-agent-contract and devtools-test")
    else:
        for s in fm["skills"]:
            if not ((kit / "skills" / s / "SKILL.md").exists() or (kit / "browser/skills" / s / "SKILL.md").exists()):
                f.fail("agent-frontmatter", f"skill {s} does not exist in the kit")
    if ": " in str(fm.get("description", "")) and not quoted.get("description"):
        f.fail("agent-frontmatter", "description has an unquoted ': ' (strict YAML validators truncate it)")
    colors = {}
    edits = parse_edits(kit)
    for a in sorted((kit / "agents").glob("*.md")):
        afm, _ = frontmatter(read(a))
        colors[a.stem] = (afm or {}).get("color")
        if "mcp__" in str((afm or {}).get("tools", "")):
            f.fail("agent-tools", f"{rel(kit, a)}: the base kit's agents must not carry MCP tools")
        if "tools" not in (afm or {}):
            # No tools: pin means the agent inherits every tool, this server's included, and the settings
            # snippet pre-approves it project-wide. An install edit must deny the server in its frontmatter.
            # The frontmatter line itself, not prose that merely mentions it, and it must keep the denials
            # the agent already has: exactly the current entries plus this server.
            current = [t.strip() for t in str((afm or {}).get("disallowedTools", "")).split(",") if t.strip()]
            want_denied = current + [f"mcp__{SERVER}"]

            def keeps_denials(new):
                return any([t.strip() for t in m.group(1).split(",") if t.strip()] == want_denied
                           for m in re.finditer(r"^disallowedTools:(.*)$", new, re.M))
            denied = any(kp == f"agents/{a.name}" and new and keeps_denials(new)
                         for _e, kp, _i, _o, new in edits)
            if not denied:
                f.fail("agent-tools", f"{a.name} has no tools: pin and inherits the server; an install edit must set its disallowedTools to "
                                      f"{', '.join(want_denied)} (the entries it has now plus mcp__{SERVER})")
    clash = [n for n, c in colors.items() if c == fm.get("color")]
    if clash:
        f.fail("agent-frontmatter", f"color {fm.get('color')} is already used by {clash}")


def check_skills(kit, f):
    skills_dir = kit / "browser/skills"
    names = sorted(d.name for d in skills_dir.iterdir() if d.is_dir())
    if names != ["devtools-test", "playwright-setup"]:
        f.fail("skill-frontmatter", f"unexpected browser skills: {names}")
    for n in names:
        p = skills_dir / n / "SKILL.md"
        fm, quoted = frontmatter(read(p))
        if fm is None:
            f.fail("skill-frontmatter", f"{n}: no front matter")
            continue
        if fm.get("name") != n:
            f.fail("skill-frontmatter", f"{n}: name does not match the directory")
        if not fm.get("description"):
            f.fail("skill-frontmatter", f"{n}: no description")
        if ": " in str(fm.get("description", "")) and not quoted.get("description"):
            f.fail("skill-frontmatter", f"{n}: description has an unquoted ': '")
        if fm.get("user-invocable") != "true":
            f.fail("skill-frontmatter", f"{n}: user-invocable must be true")
    fm, _ = frontmatter(read(skills_dir / "devtools-test/SKILL.md"))
    allowed = (fm or {}).get("allowed-tools", [])
    prefix = f"mcp__{SERVER}__"
    bare = [a[len(prefix):] for a in allowed if a.startswith(prefix)]
    if len(bare) != len(allowed):
        f.fail("skill-allowed-tools", "allowed-tools has an entry outside the devtools-local server")
    if bare != EXPECTED_ALLOWED_TOOLS:
        extra = sorted(set(bare) - set(EXPECTED_ALLOWED_TOOLS))
        missing = sorted(set(EXPECTED_ALLOWED_TOOLS) - set(bare))
        f.fail("skill-allowed-tools", f"allowed-tools differ from the reviewed set; extra {extra}, missing {missing}")
    note = read(kit / "browser/knowledge/research/chrome-devtools-mcp.md")
    for t in EXPECTED_ALLOWED_TOOLS:
        if f"`{t}`" not in note:
            f.fail("skill-allowed-tools", f"tool {t} is not documented in the research note")
    # Codex twins.
    for n in names:
        sk = kit / "browser/codex/skills" / n / "SKILL.md"
        yml = kit / "browser/codex/skills" / n / "agents/openai.yaml"
        if not sk.exists() or not yml.exists():
            f.fail("codex-twins", f"missing Codex twin for skill {n}")
            continue
        cfm, _ = frontmatter(read(sk))
        if not cfm or cfm.get("name") != n or not cfm.get("description"):
            f.fail("codex-twins", f"codex skill {n}: front matter needs name and description")
        y = read(yml)
        for k in ("display_name", "short_description", "default_prompt"):
            if not re.search(rf"^\s+{k}:\s*\S", y, re.M):
                f.fail("codex-twins", f"{n}/openai.yaml: missing {k}")
        if f"${n}" not in y:
            f.fail("codex-twins", f"{n}/openai.yaml: default_prompt must mention ${n}")
        if "references/procedure.md" not in read(sk):
            f.fail("codex-twins", f"codex skill {n}: must point at references/procedure.md")


def check_twins(kit, f):
    for a in sorted((kit / "browser/agents").glob("*.md")):
        if not (kit / "browser/codex/agents" / (a.stem + ".toml")).exists():
            f.fail("codex-twins", f"agent {a.stem} has no Codex twin")
    for t in sorted((kit / "browser/codex/agents").glob("*.toml")):
        if not (kit / "browser/agents" / (t.stem + ".md")).exists():
            f.fail("codex-twins", f"Codex agent {t.stem} has no Claude twin")


def check_mcp_exclusive(kit, f):
    for label, text in installed_texts(kit):
        for tok in MCP_TOKEN_RE.findall(text):
            problem = mcp_token_problem(tok, label)
            if problem:
                f.fail("mcp-exclusive", f"{label}: {problem}")
    for a in (kit / "agents").glob("*.md"):
        if "mcp__" in read(a):
            f.fail("mcp-exclusive", f"{rel(kit, a)}: the base kit must not mention MCP tools")


def _md_files(kit):
    out = [p for p in files_under(kit, "browser") if p.suffix == ".md"]
    out += [kit / n for n in ("README.md", "DEPLOY.md", "DEPLOY-CODEX.md")]
    return out


def check_links(kit, f):
    for p in _md_files(kit):
        text = strip_fences(read(p))
        for target in LINK_RE.findall(text) + REFDEF_RE.findall(text):
            if re.match(r"^(https?:|mailto:|#)", target):
                continue
            path = target.split("#")[0]
            if path and not exists_exact(p.parent / path, kit):
                f.fail("links", f"{rel(kit, p)}: broken link {target}")


INSTALLED_MAPS = [
    (".claude/skills/", ["skills/", "browser/skills/"]),
    (".claude/agents/", ["agents/", "browser/agents/"]),
    (".claude/rules/", ["rules/"]),
    (".claude/hooks/", ["hooks/"]),
    (".agents/skills/", ["codex/skills/", "browser/codex/skills/"]),
    (".codex/agents/", ["codex/agents/", "browser/codex/agents/"]),
    ("docs/agent-rules/", ["codex/agent-rules/"]),
    ("docs/agent-knowledge/", ["knowledge/", "browser/knowledge/"]),
]
# Files that exist only after install (copied or generated by the installer).
INSTALL_TIME = re.compile(r"^\.agents/skills/(devtools-test|playwright-setup)/(references|templates)/")


def resolve_installed(kit, path):
    for prefix, roots in INSTALLED_MAPS:
        if path.startswith(prefix):
            tail = path[len(prefix):]
            if INSTALL_TIME.match(path):
                m = re.match(r"^\.agents/skills/([\w-]+)/(.*)$", path)
                skill, rest = m.group(1), m.group(2)
                if rest == "references/procedure.md":
                    return exists_exact(kit / "browser/skills" / skill / "SKILL.md", kit)
                return exists_exact(kit / "browser/skills" / skill / rest, kit)
            m = re.search(r"[<>*{}$|]", tail)
            if m:  # a pattern: the static directory in front of it must exist
                tail = tail[:m.start()]
                tail = tail[:tail.rfind("/") + 1]
            return any(exists_exact(kit / r / tail, kit) for r in roots)
    return True  # not a path the kit installs


def check_refs(kit, f):
    pat = re.compile(r"`((?:\.claude|\.agents|\.codex|docs)/[^`\s]+)`")
    for label, text in installed_texts(kit):
        for path in pat.findall(text):
            if not resolve_installed(kit, path):
                f.fail("refs", f"{label}: `{path}` does not resolve to a kit file")
    # `references/x` and `templates/x` resolve against the skill that owns the file, never another skill.
    ref_pat = re.compile(r"`((?:references|templates)/[\w./-]+\.(?:md|tmpl))`")
    for p in files_under(kit, "browser/skills"):
        if p.suffix in (".md", ".tmpl"):
            skill = p.relative_to(kit / "browser/skills").parts[0]
            for ref in ref_pat.findall(read(p)):
                if not exists_exact(kit / "browser/skills" / skill / ref, kit):
                    f.fail("refs", f"{rel(kit, p)}: `{ref}` is not in the {skill} skill")
    for p in files_under(kit, "browser/codex/skills"):
        if p.suffix == ".md":
            skill = p.relative_to(kit / "browser/codex/skills").parts[0]
            for ref in ref_pat.findall(read(p)):
                if ref != "references/procedure.md" and not exists_exact(kit / "browser/skills" / skill / ref, kit):
                    f.fail("refs", f"{rel(kit, p)}: `{ref}` is not installed next to the {skill} Codex skill")


def parse_edits(kit):
    text = read(kit / "browser/install-edits.md")
    parts = re.split(r"(?m)^## (E\d+) `([^`]+)` → `([^`]+)`\n", text)
    edits = []
    for i in range(1, len(parts), 4):
        eid, kit_path, inst, body = parts[i:i + 4]
        m = re.search(r"Old:\n\n~~~text\n(.*?)\n~~~\n\nNew:\n\n~~~text\n(.*?)\n~~~", body, re.S)
        edits.append((eid, kit_path, inst, m.group(1) if m else None, m.group(2) if m else None))
    return edits


def _installed_for(kit_path):
    if kit_path.startswith("codex/agent-rules/"):
        return "docs/agent-rules/" + kit_path[len("codex/agent-rules/"):]
    if kit_path.startswith("codex/skills/"):
        return ".agents/skills/" + kit_path[len("codex/skills/"):]
    for src, dst in (("skills/", ".claude/skills/"), ("agents/", ".claude/agents/"),
                     ("rules/", ".claude/rules/"), ("knowledge/", "docs/agent-knowledge/")):
        if kit_path.startswith(src):
            return dst + kit_path[len(src):]
    return None


def check_install_edits(kit, f):
    edits = parse_edits(kit)
    if not edits:
        f.fail("install-edits", "no edits parsed")
        return
    ids = [e[0] for e in edits]
    if ids != [f"E{i:02d}" for i in range(1, len(edits) + 1)]:
        f.fail("install-edits", f"edit ids are not sequential: {ids}")
    texts = {}
    groups = {"claude": [], "codex": [], "knowledge": []}
    for eid, kp, inst, old, new in edits:
        if old is None or new is None:
            f.fail("install-edits", f"{eid}: could not parse Old and New blocks")
            continue
        if not (kit / kp).exists():
            f.fail("install-edits", f"{eid}: target {kp} does not exist")
            continue
        if _installed_for(kp) != inst:
            f.fail("install-edits", f"{eid}: installed path {inst} does not match the kit path {kp}")
        if "<your" in old or "<your" in new:
            f.fail("install-edits", f"{eid}: an edit must not contain a <your placeholder")
        if old == new:
            f.fail("install-edits", f"{eid}: Old and New are identical")
        cur = texts.setdefault(kp, read(kit / kp))
        if new in cur:
            f.fail("install-edits", f"{eid}: New already occurs in {kp}; the installers skip an edit whose New is present, so this one would be skipped")
            continue
        n = cur.count(old)
        if n != 1:
            f.fail("install-edits", f"{eid}: Old occurs {n} times in {kp} (must be exactly 1)")
            continue
        texts[kp] = cur.replace(old, new)
        if inst.startswith(".claude/"):
            groups["claude"].append(eid)
        elif inst.startswith((".agents/", "docs/agent-rules/")):
            groups["codex"].append(eid)
        else:
            groups["knowledge"].append(eid)

    def span(ids):
        return f"{ids[0]} to {ids[-1]}" if ids else ""
    deploy = read(kit / "DEPLOY.md")
    codex = read(kit / "DEPLOY-CODEX.md")
    for label, doc, name in (("claude", deploy, "DEPLOY.md"), ("knowledge", deploy, "DEPLOY.md"),
                             ("codex", codex, "DEPLOY-CODEX.md")):
        if groups[label] and span(groups[label]) not in doc:
            f.fail("install-edits", f"{name} does not name the edit range {span(groups[label])} ({label})")
    if groups["codex"] and span(groups["codex"]) not in deploy:
        f.fail("install-edits", f"DEPLOY.md does not point the Codex edits {span(groups['codex'])} at DEPLOY-CODEX.md")


def check_tokens(kit, f):
    # <your policy: only the profile may keep slots; skills must use the self-excluding grep pattern.
    profile = "browser/knowledge/engineering/browser-testing-profile.md"
    for p in all_browser_text_files(kit):
        r = rel(kit, p)
        if r in KIT_ONLY or r == profile:
            continue
        if "<your " in read(p):
            f.fail("token-policy", f"{r}: contains the literal '<your ' (use the self-excluding '<yo[u]r ' in a grep)")
    if "<your " not in read(kit / profile):
        f.fail("token-policy", "the profile has no <your slots left to fill")
    for r in ("browser/skills/devtools-test/SKILL.md", "browser/agents/browser-tester.md"):
        if "<yo[u]r " not in read(kit / r):
            f.fail("token-policy", f"{r}: must carry the self-excluding grep for an unfilled profile")
    # Template tokens equal the decisions table.
    used = set()
    for p in files_under(kit, "browser/skills/playwright-setup/templates"):
        used |= set(TEMPLATE_TOKEN_RE.findall(read(p)))
    table = set(re.findall(r"^\| `\{\{([A-Z0-9_]+)\}\}` \|", read(kit / "browser/skills/playwright-setup/references/decisions.md"), re.M))
    if used != table:
        f.fail("template-tokens", f"template tokens differ from the decisions table; only in templates {sorted(used - table)}, only in table {sorted(table - used)}")


def check_templates(kit, f):
    """Safety properties of the Playwright templates that a token check cannot see."""
    t = kit / "browser/skills/playwright-setup/templates"
    cfg = read(t / "playwright.config.ts.tmpl")
    # Never reuse a running server: it may be connected to a real store.
    if not re.search(r"reuseExistingServer:\s*false\b", cfg):
        f.fail("template-config", "playwright.config.ts.tmpl must set reuseExistingServer: false")
    for m in ("latches", "auth", "webServer"):
        if cfg.count(f"// BEGIN {m}") != 1 or cfg.count(f"// END {m}") != 1:
            f.fail("template-config", f"playwright.config.ts.tmpl must carry one // BEGIN {m} and one // END {m} marker")
    # The latch block throws at config load; the store variable never falls back to the app's own.
    if "throw new Error" not in cfg or "{{STORE_ENV_VAR}}" not in cfg or "{{RESET_LATCH_VAR}}" not in cfg:
        f.fail("template-config", "playwright.config.ts.tmpl must throw at load unless both latch variables are set")
    if re.search(r"process\.env\.\{\{APP_STORE_ENV_VAR\}\}", cfg):
        f.fail("template-config", "playwright.config.ts.tmpl must never read the application's own store variable")
    smoke = read(t / "smoke.spec.ts.tmpl")
    if smoke.count("// BEGIN auth") != 1 or smoke.count("// END auth") != 1:
        f.fail("template-config", "smoke.spec.ts.tmpl must carry one // BEGIN auth and one // END auth marker")


EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Za-z][\w.+-]*@((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})\b")
EXAMPLE_HOSTS = ("example.com", "example.org", "example.net", "example.test")
CRED_URL_RE = re.compile(r"[a-z][a-z0-9+.-]*://[^/\s@'\"`]+@", re.I)


def is_example_host(host):
    h = host.lower()
    return any(h == e or h.endswith("." + e) for e in EXAMPLE_HOSTS)


def check_forbidden(kit, f):
    for p in all_browser_text_files(kit):
        r = rel(kit, p)
        if r == "browser/PROVENANCE.md":
            continue
        t = read(p)
        low = t.lower()
        for word in ("myfinance", "lacommsa", "/users/", "/home/", "c:\\users", "postgres://", "postgresql://"):
            if word in low:
                f.fail("forbidden", f"{r}: contains {word!r}")
        for m in EMAIL_RE.finditer(t):
            if not is_example_host(m.group(1)):
                f.fail("forbidden", f"{r}: email-like token {m.group(0)!r}")
        if CRED_URL_RE.search(t):
            f.fail("forbidden", f"{r}: a URL with embedded credentials")


KIT_ONLY_REFS = [
    r"install-edits", r"claude-local-workflow", r"DEPLOY(?:-CODEX)?\.md", r"PROVENANCE", r"validate-kit",
    r"(?<![\w./-])browser/(?:agents|skills|knowledge|mcp|codex)\b",
]


def check_kit_paths(kit, f):
    for label, text in installed_texts(kit):
        for pat in KIT_ONLY_REFS:
            m = re.search(pat, text)
            if m:
                f.fail("kit-paths", f"{label}: installed text refers to a kit-only path ({m.group(0)})")
    # The kit folder is deleted after install, so installed browser files must not name it.
    for p in all_browser_text_files(kit):
        r = rel(kit, p)
        if r not in KIT_ONLY and re.search(r"\bkit\b", read(p), re.I):
            f.fail("kit-words", f"{r}: installed text names the kit, which is deleted after install")


def check_readme(kit, f):
    readme = read(kit / "browser/README.md")
    parts = readme.split("\n## Files\n", 1)
    if len(parts) != 2:
        f.fail("readme-tree", "browser/README.md has no '## Files' section")
        return
    section = parts[1].split("\n## ", 1)[0]
    listed = set(re.findall(r"^\| `([^`]+)` \|", section, re.M))
    actual = {str(p.relative_to(kit / "browser")) for p in files_under(kit, "browser")}
    for r in sorted(actual - listed):
        f.fail("readme-tree", f"browser/README.md Files table does not list {r}")
    for r in sorted(listed - actual):
        f.fail("readme-tree", f"browser/README.md lists {r}, which does not exist")
    top = read(kit / "README.md")
    for needle in ("browser/README.md", "browser-tester", "validate-kit"):
        if needle not in top:
            f.fail("readme-tree", f"README.md does not mention {needle}")
    # The step headings themselves; both names also occur in prose, which would hide a deleted step.
    if (not re.search(r"(?m)^6b\. \*\*Optional browser-testing layer", read(kit / "DEPLOY.md"))
            or not re.search(r"(?m)^## Step 2b:", read(kit / "DEPLOY-CODEX.md"))):
        f.fail("readme-tree", "DEPLOY.md needs the Step 6b heading and DEPLOY-CODEX.md needs the Step 2b heading")


def check_deploy_paths(kit, f):
    for name in ("DEPLOY.md", "DEPLOY-CODEX.md"):
        t = read(kit / name)
        refs = [m for m in re.findall(r"claude-local-workflow/([\w./*${}-]+)", t)]
        if name == "DEPLOY-CODEX.md":
            refs += [("browser/" + m) for m in re.findall(r"\$B/([\w./*-]+)", t)]
        for ref in refs:
            ref = ref.rstrip(".,;:)'\"`")
            if not ref or "$" in ref and "{" in ref:
                continue
            if not glob.glob(str(kit / ref)):
                f.fail("deploy-paths", f"{name}: {ref} matches nothing in the kit")


def edit_new(edits, target, needle):
    for _e, kp, _i, _o, new in edits:
        if kp == target and new and needle in new:
            return new
    return ""


def check_roster(kit, f):
    fm, _ = frontmatter(read(kit / "browser/agents/browser-tester.md"))
    claude_tier = (fm or {}).get("model"), (fm or {}).get("effort")
    edits = parse_edits(kit)
    row = [ln for ln in edit_new(edits, "rules/agents-roster.md", "| `browser-tester`").split("\n") if "`browser-tester`" in ln]
    if not row or f"`{claude_tier[0]}` | `{claude_tier[1]}`" not in row[0]:
        f.fail("roster", f"the Claude roster edit does not carry the agent's tier {claude_tier}")
    readme_rows = [ln for ln in read(kit / "README.md").split("\n") if ln.startswith("| `browser-tester`")]
    if not readme_rows or f"{claude_tier[0]} / {claude_tier[1]}" not in readme_rows[0]:
        f.fail("roster", "README.md roster row does not carry the agent's tier")
    try:
        t = tomllib.loads(read(kit / "browser/codex/agents/browser-tester.toml"))
    except Exception:  # noqa: BLE001
        return
    model, effort = t.get("model"), t.get("model_reasoning_effort")
    codex_row = edit_new(edits, "codex/skills/local-workflow/references/subagent-best-practices.md", "`browser-tester`")
    if f"`{model}` / {effort}" not in codex_row:
        f.fail("roster", f"the Codex roster edit does not carry {model} / {effort}")
    dc = read(kit / "DEPLOY-CODEX.md")
    if not re.search(rf"\| `browser-tester`[^|]*\| `{re.escape(model)}` / `{re.escape(effort)}` \|", dc):
        f.fail("roster", f"DEPLOY-CODEX.md tier table does not carry {model} / {effort}")


def check_guard(kit, f):
    if shutil.which("jq") is None or shutil.which("git") is None:
        f.skipped.append(("guard", "jq or git missing"))
        return
    r = subprocess.run(["bash", "hooks/run-guard-tests.sh", "hooks/cases.txt"], cwd=kit,
                       capture_output=True, text=True, timeout=600)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    if r.returncode != 0 or not last.endswith("fail=0"):
        f.fail("guard", f"hooks/run-guard-tests.sh did not end fail=0: {last!r}")


def check_capture(kit, f):
    r = subprocess.run([sys.executable, "hooks/run-capture-tests.py"], cwd=kit, capture_output=True, text=True, timeout=600)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    if r.returncode != 0 or last != "all capture cases passed":
        f.fail("capture", f"hooks/run-capture-tests.py did not pass: {last!r}")


# event -> (matcher, the hook script its one command runs)
PROPOSAL_HOOKS = {
    "SubagentStop": (None, "knowledge-proposal-capture.sh"),
    "PostToolUse": ("SubagentHandback", "knowledge-proposal-capture.sh"),
    "SessionStart": (None, "proposals-pending.sh"),
}


def check_proposals(kit, f):
    """The inbox chain: the hook's header, the shipped inbox file, the settings snippet and the procedure agree."""
    m = re.search(r'HEADER = """(.*?)"""', read(kit / "hooks/knowledge-proposal-capture.py"), re.S)
    if not m or read(kit / "knowledge/PROPOSALS.md") != m.group(1).rstrip("\n") + "\n":
        f.fail("proposals", "knowledge/PROPOSALS.md is not the header the capture hook writes")
    for name in ("skills/local-workflow/references/knowledge-proposals.md", "codex/skills/local-workflow/references/knowledge-proposals.md"):
        if not (kit / name).is_file():
            f.fail("proposals", f"{name} is missing")
    try:
        hooks = json.loads(read(kit / "hooks/proposals-settings-snippet.json")).get("hooks", {})
    except Exception:  # noqa: BLE001  the json check reports the parse error
        return
    if set(hooks) != set(PROPOSAL_HOOKS):
        f.fail("proposals", f"the proposals snippet registers {sorted(hooks)}, expected {sorted(PROPOSAL_HOOKS)}")
    for event, (matcher, script) in PROPOSAL_HOOKS.items():
        entries = hooks.get(event) or []
        cmds = [h.get("command", "") for e in entries for h in e.get("hooks", [])]
        if len(entries) != 1 or entries[0].get("matcher") != matcher or len(cmds) != 1 or not cmds[0].endswith(f'/.claude/hooks/{script}"'):
            f.fail("proposals", f"the proposals snippet needs one {event} entry (matcher {matcher!r}) that runs {script}")
        if not (kit / "hooks" / script).is_file():
            f.fail("proposals", f"hooks/{script} is missing")


def check_glossary(kit, f):
    """The kickoff chain: both skills carry it, and the seed glossary resolves in a trial install of each runtime."""
    a = kit / "skills/local-workflow/scripts/check-glossary.py"
    b = kit / "codex/skills/local-workflow/scripts/check-glossary.py"
    if not a.is_file() or not b.is_file() or read(a) != read(b):
        f.fail("glossary", "check-glossary.py must sit in both skills, with the same content")
        return
    for p in sorted((kit / "skills/local-workflow/references/playbooks").glob("*.md")):
        if not re.search(r"(?m)^\*\*Kickoff:\*\* ", read(p)):
            f.fail("glossary", f"{rel(kit, p)} has no **Kickoff:** line")
    for skill in ("skills/local-workflow", "codex/skills/local-workflow"):
        if not (kit / skill / "references/kickoff.md").is_file() or "references/kickoff.md" not in read(kit / skill / "SKILL.md"):
            f.fail("glossary", f"{skill}: SKILL.md must point at references/kickoff.md, and the file must exist")
    # Each layout maps kit folders to where they install; the links keep the kit read-only.
    layouts = {
        "Claude": [(".claude/skills", "skills"), (".claude/rules", "rules"), ("docs/agent-knowledge", "knowledge")],
        "Codex-only": [(".agents/skills/local-workflow", "codex/skills/local-workflow"), ("docs/agent-rules", "codex/agent-rules"),
                       ("docs/agent-knowledge/glossary.md", "knowledge/glossary.md"),
                       ("docs/agent-knowledge/PROPOSALS.md", "knowledge/PROPOSALS.md"),
                       ("docs/agent-knowledge/glossary/workflow.md", "codex/glossary/workflow.md")],
    }
    for name, links in layouts.items():
        with tempfile.TemporaryDirectory() as tmp:
            for dst, src in links:
                d = Path(tmp) / dst
                d.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(kit / src, d)
            r = subprocess.run([sys.executable, str(a), tmp], capture_output=True, text=True, timeout=120)
            if r.returncode != 0:
                found = [ln.strip() for ln in r.stdout.splitlines() if ln.startswith("  ")][:3] or [r.stdout.strip()[-200:] or r.stderr.strip()[-200:]]
                f.fail("glossary", f"{name} trial install: the glossary checker reports {found}")


def check_merge_commands(kit, f):
    """Run the exact jq commands DEPLOY.md gives, on fixtures, and check the results."""
    if shutil.which("jq") is None:
        f.skipped.append(("merge-commands", "jq missing"))
        return
    deploy = read(kit / "DEPLOY.md")
    mcp_cmd = re.search(r"`(jq -s '\.\[0\] as \$a[^`]*)`", deploy)
    set_cmd = re.search(r"`(jq --slurpfile s [^`]*)`", deploy)
    flags_cmd = re.search(r"`(jq -e '\.mcpServers\[[^`]*)`", deploy)
    perms_cmd = re.search(r"`(jq -e '\(\(\.permissions\.allow[^`]*)`", deploy)
    if not (mcp_cmd and set_cmd and flags_cmd and perms_cmd):
        f.fail("merge-commands", "DEPLOY.md does not carry the jq merge and confirmation commands")
        return
    mcp_cmd, set_cmd = mcp_cmd.group(1), set_cmd.group(1)
    flags_cmd = flags_cmd.group(1)
    perms_cmd = perms_cmd.group(1)
    deny_all = [f"mcp__{SERVER}__{t}" for t in UNUSED_TOOLS]
    with tempfile.TemporaryDirectory() as tmp:
        # The commands run through bash, so they must never see the real kit: they get a copy of the
        # snippets under a stand-in kit folder, and whatever a command does to that folder stays here.
        shadow = Path(tmp) / "claude-local-workflow"
        shutil.copytree(kit / "browser/mcp", shadow / "browser/mcp")
        base = shlex.quote(str(shadow)) + "/"
        mcp_cmd = mcp_cmd.replace("claude-local-workflow/", base)
        set_cmd = set_cmd.replace("claude-local-workflow/", base)

        def bash(cmd, cwd):
            # No terminal on stdin and a time limit: a command that loses its file argument must fail, not hang.
            try:
                return subprocess.run(["bash", "-c", cmd], cwd=cwd, capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL, timeout=60)
            except subprocess.TimeoutExpired:
                return subprocess.CompletedProcess(["bash", "-c", cmd], 124, "", "timed out")

        def run(cmd, cwd):
            r = bash(cmd, cwd)
            if r.returncode != 0:
                f.fail("merge-commands", f"command failed: {r.stderr.strip()[:200]}")
            return r.returncode == 0

        def case(name, files):
            d = Path(tmp) / name
            (d / ".claude").mkdir(parents=True)
            for k, v in files.items():
                (d / k).write_text(v)
            return d
        # .mcp.json: other server kept, ours added; an existing devtools-local is kept; idempotent.
        d = case("mcp1", {".mcp.json": '{"mcpServers":{"other":{"command":"x"}}}'})
        if run(mcp_cmd, d):
            got = json.loads((d / ".mcp.json.new").read_text()) if (d / ".mcp.json.new").exists() else json.loads((d / ".mcp.json").read_text())
            if sorted(got["mcpServers"]) != ["devtools-local", "other"] or got["mcpServers"]["other"] != {"command": "x"}:
                f.fail("merge-commands", f".mcp.json merge lost or changed a server: {got}")
        d = case("mcp2", {".mcp.json": '{"mcpServers":{"devtools-local":{"command":"custom"}}}'})
        if run(mcp_cmd, d):
            got = json.loads((d / ".mcp.json").read_text())
            if got["mcpServers"] != {"devtools-local": {"command": "custom"}}:
                f.fail("merge-commands", f"an existing devtools-local entry was overwritten: {got}")
        # settings: existing entries and keys kept, our allow and deny entries added once.
        d = case("set1", {".claude/settings.json": '{"permissions":{"allow":["Bash(ls)"],"deny":["Read(./.env)"]},"hooks":{"x":1}}'})
        if run(set_cmd, d) and run(set_cmd, d):
            got = json.loads((d / ".claude/settings.json").read_text())
            # jq's unique sorts, so compare the lists as sets (each entry exactly once).
            perms = got.get("permissions", {})
            ok = (sorted(perms.get("allow", [])) == sorted(["Bash(ls)", f"mcp__{SERVER}"])
                  and sorted(perms.get("deny", [])) == sorted(["Read(./.env)"] + deny_all) and got.get("hooks") == {"x": 1})
            if not ok:
                f.fail("merge-commands", f"settings merge is wrong or not idempotent: {got}")
        d = case("set2", {".claude/settings.json": "{}"})
        if run(set_cmd, d):
            got = json.loads((d / ".claude/settings.json").read_text())
            perms = got.get("permissions", {})
            if list(got) != ["permissions"] or perms.get("allow") != [f"mcp__{SERVER}"] or sorted(perms.get("deny", [])) != sorted(deny_all):
                f.fail("merge-commands", f"settings merge into an empty file is wrong: {got}")

        # The confirmation commands must pass on a merged result and fail on an unmerged or hand-edited one.
        def expect_exit(label, cmd, cwd, ok):
            r = bash(cmd, cwd)
            if (r.returncode == 0) != ok or (ok and r.stdout.strip() != "true"):
                f.fail("merge-commands", f"{label}: expected {'true' if ok else 'a non-zero exit'}, got exit {r.returncode} {r.stdout.strip()!r}")
        d = case("flags1", {".mcp.json": read(kit / "browser/mcp/mcp.json.snippet")})
        expect_exit("flag check on the shipped entry", flags_cmd, d, True)
        d = case("flags2", {".mcp.json": '{"mcpServers":{"devtools-local":{"command":"custom"}}}'})
        expect_exit("flag check on a custom entry", flags_cmd, d, False)
        d = case("perms1", {".claude/settings.json": json.dumps(json.loads(read(kit / "browser/mcp/settings-snippet.json")))})
        expect_exit("permission check on the shipped snippet", perms_cmd, d, True)
        d = case("perms2", {".claude/settings.json": f'{{"permissions":{{"allow":["mcp__{SERVER}"]}}}}'})
        expect_exit("permission check without the deny entries", perms_cmd, d, False)
        d = case("perms3", {".claude/settings.json": "{}"})
        expect_exit("permission check on an empty file", perms_cmd, d, False)
        # Each deny entry is load-bearing: a file that denies only some of the three unused tools must fail.
        for keep in deny_all:
            others = [t for t in deny_all if t != keep]
            d = case(f"perms-missing-{keep}", {".claude/settings.json": json.dumps(
                {"permissions": {"allow": [f"mcp__{SERVER}"], "deny": others}})})
            expect_exit(f"permission check missing {keep}", perms_cmd, d, False)


def check_selftest(kit, f):
    """The helpers the checks lean on, tried on strings that must and must not match."""
    def expect(name, cond):
        if not cond:
            f.fail("selftest", name)
    s = strip_fences("a\n````md\n```\ninner\n```\n````\nb\n  ```sh\nx\n  ```\nc")
    expect("strip_fences: nested and indented fences", s.split("\n") == ["a", "b", "c"])
    expect("links: titled and angle-bracket forms", LINK_RE.findall('[a](x.md "t") [b](<y.md>)') == ["x.md", "y.md"])
    expect("links: reference definition", REFDEF_RE.findall("[r]: z.md") == ["z.md"])
    bad = ["mailto:dev@acme-corp.io", "ops/dev@acme.io", "x@example.com.attacker.io"]
    ok = ["a@sub.example.com", "user@example.com", "127.0.0.1:55440@db.example.com"]
    expect("email: flagged forms", all(m and not is_example_host(m.group(1)) for m in (EMAIL_RE.search(s) for s in bad)))
    expect("email: allowed forms", all(not (m := EMAIL_RE.search(s)) or is_example_host(m.group(1)) for s in ok))
    expect("credentialed URL", all(CRED_URL_RE.search(s) for s in ("HTTPS://admin:pw@h/x", "https://ghp_x@github.com")))
    expect("credentialed URL: none", not CRED_URL_RE.search("https://example.com/a@b"))
    good = ["mcp__", f"mcp__{SERVER}", f"mcp__{SERVER}__*", f"mcp__{SERVER}__click"]
    nope = [f"mcp__{SERVER}X", f"mcp__{SERVER}X__click", f"mcp__{SERVER}__rm_rf", "mcp__other__click", "mcp__*", "mcp__chrome-devtools__click"]
    expect("mcp tokens: allowed", all(mcp_token_problem(x, "browser/x.md") is None for x in good))
    expect("mcp tokens: refused", all(mcp_token_problem(x, "browser/x.md") for x in nope))
    expect("mcp tokens: user-scope name only in the three notes",
           mcp_token_problem("mcp__chrome-devtools__click", "browser/knowledge/research/chrome-devtools-mcp.md") is None)
    expect("mcp tokens: server-level user-scope name refused outside the agent and the notes",
           mcp_token_problem("mcp__claude-in-chrome", "browser/x.md") and mcp_token_problem("mcp__chrome-devtools", "browser/x.md"))
    expect("mcp tokens: server-level user-scope names allowed in the agent's disallowedTools",
           all(mcp_token_problem(t, AGENT_FILE) is None for t in USER_SCOPE_SERVERS))
    expect("mcp tokens: user-scope tools still refused in the agent", mcp_token_problem("mcp__chrome-devtools__click", AGENT_FILE))
    expect("added_text", added_text("A", "xAy") == "xy" and added_text("A", "B") == "B")


CHECKS = [
    ("selftest", check_selftest),
    ("json", check_json), ("toml", check_toml), ("mcp", check_mcp), ("settings", check_settings),
    ("agents", check_agents), ("skills", check_skills), ("twins", check_twins),
    ("mcp-exclusive", check_mcp_exclusive), ("links", check_links), ("refs", check_refs),
    ("install-edits", check_install_edits), ("tokens", check_tokens), ("templates", check_templates),
    ("forbidden", check_forbidden),
    ("kit-paths", check_kit_paths), ("readme", check_readme), ("deploy-paths", check_deploy_paths),
    ("roster", check_roster), ("proposals", check_proposals), ("glossary", check_glossary),
]
SLOW = [("merge-commands", check_merge_commands), ("guard", check_guard), ("capture", check_capture)]


def run_checks(kit, slow=False, only=None, guard=True, capture=True):
    f = Findings()
    skip = ({"guard"} if not guard else set()) | ({"capture"} if not capture else set())
    todo = list(CHECKS) + ([c for c in SLOW if c[0] not in skip] if slow else [])
    for name, fn in todo:
        if only and name not in only:
            continue
        before = len(f.failed)
        try:
            fn(kit, f)
        except Exception as e:  # noqa: BLE001
            f.fail("check-crash", f"{name}: {type(e).__name__}: {e}")
        if len(f.failed) == before and name not in {c for c, _ in f.skipped}:
            f.passed.append(name)
    return f


# ---------------------------------------------------------------- mutations

def _sub(path, old, new, count=1):
    t = read(path)
    if old not in t:  # not an assert: python -O must not turn a missing anchor into a silent no-op
        raise AssertionError(f"mutation anchor missing in {path}: {old!r}")
    Path(path).write_text(t.replace(old, new, count), encoding="utf-8")


def _append(path, text):
    Path(path).write_text(read(path) + text, encoding="utf-8")


def _sub_all(path, old, new):
    t = read(path)
    if old not in t:
        raise AssertionError(f"mutation anchor missing in {path}: {old!r}")
    Path(path).write_text(t.replace(old, new), encoding="utf-8")


def _edit_new_append(k, eid, extra):
    """Add a line to the New block of one install edit."""
    p = k / "browser/install-edits.md"
    t = read(p)
    start = t.index(f"## {eid} ")
    nxt = t.find("\n## E", start + 5)
    end = nxt if nxt >= 0 else len(t)
    sect = t[start:end]
    i = sect.rindex("\n~~~")
    p.write_text(t[:start] + sect[:i] + "\n" + extra + sect[i:] + t[end:], encoding="utf-8")


def mutations():
    snip = "browser/mcp/mcp.json.snippet"
    agent = "browser/agents/browser-tester.md"
    skill = "browser/skills/devtools-test/SKILL.md"
    wf = "knowledge/glossary/workflow.md"
    return [
        ("inbox file drifts from the hook's header", "proposals", lambda k: _append(k / "knowledge/PROPOSALS.md", "\nextra\n")),
        ("proposals snippet loses the hand-back matcher", "proposals", lambda k: _sub(k / "hooks/proposals-settings-snippet.json", '"matcher": "SubagentHandback"', '"matcher": "Agent"')),
        ("proposals snippet loses the session-start count", "proposals", lambda k: _sub(k / "hooks/proposals-settings-snippet.json", "proposals-pending.sh", "proposals-count.sh")),
        ("seed glossary cites a missing file", "glossary", lambda k: _sub(k / wf, "references/review-gate.md", "references/review-gates.md")),
        ("Codex seed glossary cites a Claude path", "glossary", lambda k: _sub_all(k / "codex/glossary/workflow.md", "docs/agent-rules/agents-roster.md", ".claude/rules/agents-roster.md")),
        ("playbook loses its Kickoff line", "glossary", lambda k: _sub(k / "skills/local-workflow/references/playbooks/feature.md", "**Kickoff:** ", "**Kick-off:** ")),
        ("glossary checker copies drift", "glossary", lambda k: _append(k / "codex/skills/local-workflow/scripts/check-glossary.py", "\n# drift\n")),
        ("broken JSON", "json", lambda k: _sub(k / snip, '"mcpServers"', '"mcpServers",,')),
        ("dropped about:blank escape", "mcp-allowlist", lambda k: _sub(k / snip, "about\\\\:blank", "about:blank")),
        ("second MCP server", "mcp-single", lambda k: _sub(k / snip, '"devtools-local": {', '"other": {"command": "x"}, "devtools-local": {')),
        ("unpinned MCP package", "mcp-pin", lambda k: _sub(k / snip, "chrome-devtools-mcp@", "chrome-devtools-mcp-")),
        ("usage statistics left on", "mcp-flags", lambda k: _sub(k / snip, "--no-usage-statistics", "--x-usage-statistics")),
        ("wildcard-port http origin", "mcp-allowlist", lambda k: _sub(k / snip, "http://localhost:4310/*", "http://localhost:*/*")),
        ("Codex pin drift", "mcp-codex-parity", lambda k: _sub(k / "browser/codex/mcp/config-snippet.toml", "chrome-devtools-mcp@", "chrome-devtools-mcp@9.9.9-")),
        ("settings widened", "settings-snippet", lambda k: _sub(k / "browser/mcp/settings-snippet.json", "mcp__devtools-local", "mcp__devtools-local\", \"mcp__other")),
        ("agent gains another MCP server", "agent-tools", lambda k: _sub(k / agent, "mcp__devtools-local\n", "mcp__devtools-local, mcp__chrome-devtools\n")),
        ("agent tools wildcard", "agent-tools", lambda k: _sub(k / agent, "mcp__devtools-local\n", "mcp__*\n")),
        ("agent loses the contract skill", "agent-frontmatter", lambda k: _sub(k / agent, "  - house-agent-contract\n", "")),
        ("skill allows upload_file", "skill-allowed-tools", lambda k: _sub(k / skill, "  - mcp__devtools-local__list_pages\n", "  - mcp__devtools-local__upload_file\n  - mcp__devtools-local__list_pages\n")),
        ("Codex skill twin removed", "codex-twins", lambda k: shutil.rmtree(k / "browser/codex/skills/playwright-setup")),
        ("Codex agent twin removed", "codex-twins", lambda k: os.remove(k / "browser/codex/agents/browser-tester.toml")),
        ("user-scope tool name in a skill", "mcp-exclusive", lambda k: _append(k / "browser/skills/playwright-setup/references/ci.md", "\nUse `mcp__chrome-devtools__new_page`.\n")),
        ("broken markdown link", "links", lambda k: _append(k / "browser/README.md", "\n[x](nope/missing.md)\n")),
        ("dangling installed path", "refs", lambda k: _append(k / "browser/skills/devtools-test/references/checks.md", "\nSee `.claude/skills/devtools-test/references/nope.md`.\n")),
        ("install-edits anchor drifts", "install-edits", lambda k: _sub(k / "browser/install-edits.md", "| `bulk-editor` | `opus` | `low` |\n~~~\n\nNew", "| `bulk-editor` | `opus` | `medium` |\n~~~\n\nNew")),
        ("edit target loses its anchor", "install-edits", lambda k: _sub(k / "rules/agents-roster.md", "is the only web tier.", "is the sole web tier.")),
        ("literal <your in a skill", "token-policy", lambda k: _append(k / skill, "\nRun grep '<your ' to check.\n")),
        ("template token not in the table", "template-tokens", lambda k: _append(k / "browser/skills/playwright-setup/templates/smoke.spec.ts.tmpl", "\n// {{NEW_TOKEN}}\n")),
        ("downstream project named", "forbidden", lambda k: _append(k / "browser/skills/devtools-test/references/checks.md", "\nAs in myfinance.\n")),
        ("absolute user path", "forbidden", lambda k: _append(k / "browser/knowledge/research/playwright-behaviors.md", "\nSee /Users/someone/x.\n")),
        ("real email", "forbidden", lambda k: _append(k / "browser/knowledge/engineering/ui-and-browser-testing.md", "\nAsk dev@acme-corp.io.\n")),
        ("credentialed URL", "forbidden", lambda k: _append(k / "browser/skills/playwright-setup/references/ci.md", "\nUse driver://admin:hunter2@db.internal/x\n")),
        ("kit-only path in an installed file", "kit-paths", lambda k: _append(k / skill, "\nSee DEPLOY.md.\n")),
        ("README tree misses a file", "readme-tree", lambda k: _sub(k / "browser/README.md", "| `skills/playwright-setup/references/ci.md` |", "| `skills/playwright-setup/references/ci-x.md` |")),
        ("DEPLOY cites a missing kit file", "deploy-paths", lambda k: _sub(k / "DEPLOY.md", "browser/agents/browser-tester.md", "browser/agents/browser-tester-x.md")),
        ("roster tier drift", "roster", lambda k: _sub(k / "README.md", "| sonnet / high |", "| opus / high |")),
        ("remote-debugging URL flag added", "mcp-args", lambda k: _sub(k / snip, '"--isolated",', '"--isolated",\n        "--browserUrl", "http://127.0.0.1:9222",')),
        ("equals-form allowlist flag added", "mcp-args", lambda k: _sub(k / snip, '"--isolated",', '"--isolated",\n        "--allowed-url-pattern=https://*/*",')),
        ("isolated flag dropped", "mcp-flags", lambda k: _sub(k / snip, '"--isolated",', "")),
        ("CrUX flag dropped", "mcp-flags", lambda k: _sub(k / snip, '"--no-performance-crux",', "")),
        ("update-check env dropped", "mcp-flags", lambda k: _sub(k / snip, "CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS", "CHROME_DEVTOOLS_MCP_OTHER")),
        ("Codex agent sandbox widened", "toml", lambda k: _sub(k / "browser/codex/agents/browser-tester.toml", 'sandbox_mode = "read-only"', 'sandbox_mode = "workspace-write"')),
        ("pinned-server name with a typo suffix", "mcp-exclusive", lambda k: _append(k / "browser/skills/playwright-setup/references/ci.md", "\nUse `mcp__devtools-localX__click`.\n")),
        ("tool the server does not list", "mcp-exclusive", lambda k: _append(k / "browser/skills/playwright-setup/references/ci.md", "\nUse `mcp__devtools-local__rm_rf`.\n")),
        ("install edit adds a user-scope tool", "mcp-exclusive", lambda k: _edit_new_append(k, "E03", "Use mcp__chrome-devtools__new_page.")),
        ("install edit names a kit path", "kit-paths", lambda k: _edit_new_append(k, "E03", "See DEPLOY.md.")),
        ("browser path in installed text", "kit-paths", lambda k: _append(k / "browser/skills/devtools-test/references/checks.md", "\nSee browser/skills/x.\n")),
        ("the word kit in installed text", "kit-words", lambda k: _append(k / "browser/skills/devtools-test/references/checks.md", "\nInstalled from the kit.\n")),
        ("Step 6b heading dropped from DEPLOY", "readme-tree", lambda k: _sub(k / "DEPLOY.md", "6b. **Optional browser-testing layer**", "6x. **Optional browser-testing layer**")),
        ("Step 2b heading dropped from DEPLOY-CODEX", "readme-tree", lambda k: _sub(k / "DEPLOY-CODEX.md", "## Step 2b:", "## Step 2x:")),
        ("merge command overwrites an existing server", "merge-commands", lambda k: _sub(k / "DEPLOY.md", "then $a else $a * $b end", "then $b else $a * $b end")),
        ("settings deny dropped", "settings-snippet", lambda k: _sub(k / "browser/mcp/settings-snippet.json", "mcp__devtools-local__drag", "mcp__devtools-local__click")),
        ("agent loses its user-scope denial", "agent-tools", lambda k: _sub(k / agent, "disallowedTools: mcp__claude-in-chrome, mcp__chrome-devtools\n", "")),
        ("agent denial loses one server", "agent-tools", lambda k: _sub(k / agent, "mcp__claude-in-chrome, mcp__chrome-devtools\n", "mcp__chrome-devtools\n")),
        ("research-specialist loses its MCP denial", "agent-tools", lambda k: _sub(k / "browser/install-edits.md", "disallowedTools: Write, Edit, NotebookEdit, Agent, mcp__devtools-local\n---\n~~~", "disallowedTools: Write, Edit, NotebookEdit, Agent\n---\n~~~")),
        ("research-specialist edit drops its write denials", "agent-tools", lambda k: _sub(k / "browser/install-edits.md", "disallowedTools: Write, Edit, NotebookEdit, Agent, mcp__devtools-local\n---\n~~~", "disallowedTools: mcp__devtools-local\n---\n~~~")),
        ("permission check stops covering two deny entries", "merge-commands", lambda k: _sub(k / "DEPLOY.md", ' and ((.permissions.deny // []) | index("mcp__devtools-local__upload_file")) != null and ((.permissions.deny // []) | index("mcp__devtools-local__take_heapsnapshot")) != null', "")),
        ("merge command drops the deny list", "merge-commands", lambda k: _sub(k / "DEPLOY.md", ".permissions.deny = ", ".permissions.denyx = ")),
        ("template reuses a running server", "template-config", lambda k: _sub(k / "browser/skills/playwright-setup/templates/playwright.config.ts.tmpl", "reuseExistingServer: false", "reuseExistingServer: !process.env.CI")),
        ("template latch block markers lost", "template-config", lambda k: _sub_all(k / "browser/skills/playwright-setup/templates/playwright.config.ts.tmpl", "// BEGIN latches", "// BEGIN latch")),
        ("template falls back to the app's store", "template-config", lambda k: _sub(k / "browser/skills/playwright-setup/templates/playwright.config.ts.tmpl", "const storeUrl = process.env.{{STORE_ENV_VAR}}", "const storeUrl = process.env.{{STORE_ENV_VAR}} ?? process.env.{{APP_STORE_ENV_VAR}}")),
        ("base agent gains an MCP tool", "agent-tools", lambda k: _sub(k / "agents/code-digester.md", "tools: Read, Grep, Glob, Bash, Skill, ToolSearch", "tools: Read, Grep, Glob, Bash, Skill, ToolSearch, mcp__devtools-local")),
    ]


def run_mutations(kit, f):
    with tempfile.TemporaryDirectory() as tmp:
        def fresh(name):
            dst = Path(tmp) / name
            shutil.copytree(kit, dst, ignore=shutil.ignore_patterns(".git", "tools", "node_modules", ".DS_Store"))
            return dst
        base = run_checks(fresh("baseline"), slow=True, guard=False, capture=False)
        if base.failed:
            f.fail("mutations", f"the pristine copy fails its own checks: {base.failed[:3]}")
            return
        skipped_in_base = {c for c, _ in base.skipped}
        for i, (name, expect, fn) in enumerate(mutations()):
            if expect in skipped_in_base:
                f.skipped.append((f"mutation '{name}'", f"its check ({expect}) was skipped in the baseline"))
                continue
            try:
                k = fresh(f"m{i}")
                fn(k)
            except (AssertionError, ValueError, OSError, shutil.Error) as e:
                # A mutation whose anchor is gone, or that cannot be applied, must fail loudly, not crash the run.
                f.fail("mutations", f"{name}: could not be applied: {e}")
                continue
            got = run_checks(k, slow=True, guard=False, capture=False)
            hit = got.failed_checks()
            if expect not in hit:
                f.fail("mutations", f"{name}: expected a {expect!r} failure, got {sorted(hit) or 'none'}")
            elif "check-crash" in hit:
                f.fail("mutations", f"{name}: a check crashed instead of reporting: {got.failed[:2]}")


# ---------------------------------------------------------------- e2e

def run_e2e(kit, f):
    """Scaffold a throwaway app, fill the Playwright templates, expect a green run. Needs network."""
    import socket
    if shutil.which("npm") is None or shutil.which("node") is None:
        f.fail("e2e", "node and npm are required")
        return
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    tokens = {
        "TEST_DIR": "./tests/e2e", "BASE_URL": f"http://localhost:{port}",
        "START_COMMAND": f"node server.js {port}", "SERVER_TIMEOUT_MS": "30000",
        "STORE_ENV_VAR": "E2E_STORE_URL", "APP_STORE_ENV_VAR": "APP_STORE_URL",
        "RESET_LATCH_VAR": "E2E_ALLOW_RESET", "AUTH_STATE_PATH": "playwright/.auth/user.json",
        "SIGN_IN_PATH": "/login", "EMAIL_LABEL": "Email", "PASSWORD_LABEL": "Password",
        "SUBMIT_NAME": "Sign in", "SIGNED_IN_HEADING": "Dashboard", "PUBLIC_PATH": "/",
        "PUBLIC_HEADING": "Welcome", "PROTECTED_PATH": "/dashboard", "PROTECTED_HEADING": "Dashboard",
        "NODE_VERSION": "22", "INSTALL_COMMAND": "npm ci", "STORE_URL_CI": "disposable-local-store",
    }
    server = '''const http = require('node:http')
const port = Number(process.argv[2])
const page = (h1, body = '') => `<!doctype html><html lang="en"><head><title>${h1}</title></head><body><main><h1>${h1}</h1>${body}</main></body></html>`
http.createServer((req, res) => {
  const signedIn = /(^|; )sid=1/.test(req.headers.cookie || '')
  const send = (code, html, headers = {}) => { res.writeHead(code, { 'content-type': 'text/html', ...headers }); res.end(html) }
  if (req.method === 'POST' && req.url === '/login') return send(303, '', { location: '/dashboard', 'set-cookie': 'sid=1; Path=/; HttpOnly' })
  if (req.url === '/login') return send(200, page('Sign in page', '<form method="post" action="/login"><label>Email <input name="email" type="email"></label><label>Password <input name="password" type="password"></label><button type="submit">Sign in</button></form>'))
  if (req.url === '/dashboard') return signedIn ? send(200, page('Dashboard')) : send(303, '', { location: '/login' })
  if (req.url === '/') return send(200, page('Welcome'))
  send(404, page('Not found'))
}).listen(port, '127.0.0.1')
'''
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp)

        def stop(p):
            # SIGTERM first: Playwright starts its web server and browser detached, each in its own
            # process group, and only its own SIGTERM/SIGINT handlers take them down. SIGKILL is the fallback.
            for sig, wait in ((signal.SIGTERM, 15), (signal.SIGKILL, 5)):
                try:
                    os.killpg(p.pid, sig)
                except ProcessLookupError:
                    return
                try:
                    p.wait(timeout=wait)
                    return
                except subprocess.TimeoutExpired:
                    continue

        def sh(*cmd, env=None, timeout=900):
            e = dict(os.environ)
            e.update(env or {})
            # Own process group, so a timeout or Ctrl-C can signal the whole tree (Ctrl-C would not reach it otherwise).
            p = subprocess.Popen(list(cmd), cwd=app, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                 env=e, start_new_session=True)
            try:
                out, err = p.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                stop(p)
                try:
                    out, err = p.communicate(timeout=15)
                except subprocess.TimeoutExpired:
                    out, err = "", ""
                return subprocess.CompletedProcess(list(cmd), 124, out, err + "\ntimed out")
            except BaseException:
                stop(p)
                raise
            return subprocess.CompletedProcess(list(cmd), p.returncode, out, err)
        (app / "server.js").write_text(server)
        (app / "tests/e2e").mkdir(parents=True)
        tpl = kit / "browser/skills/playwright-setup/templates"
        for src, dst in (("playwright.config.ts.tmpl", "playwright.config.ts"),
                         ("auth.setup.ts.tmpl", "tests/e2e/auth.setup.ts"),
                         ("smoke.spec.ts.tmpl", "tests/e2e/smoke.spec.ts")):
            text = read(tpl / src)
            for k, v in tokens.items():
                text = text.replace("{{" + k + "}}", v)
            if "{{" in text:
                f.fail("e2e", f"{src}: unreplaced token after substitution")
                return
            (app / dst).write_text(text)
        for cmd in (("npm", "init", "-y"), ("npm", "pkg", "set", "type=commonjs")):
            r = sh(*cmd)
            if r.returncode != 0:
                f.fail("e2e", f"{' '.join(cmd)} failed: {r.stderr.strip()[-200:]}")
                return
        ver = sh("npm", "view", "@playwright/test", "version").stdout.strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
            f.fail("e2e", f"npm view @playwright/test version gave {ver!r} (network?)")
            return
        r = sh("npm", "install", "--save-dev", "--save-exact", "--no-audit", "--no-fund", f"@playwright/test@{ver}")
        if r.returncode != 0:
            f.fail("e2e", f"npm install failed: {r.stderr.strip()[-300:]}")
            return
        r = sh("npx", "playwright", "install", "chromium")
        if r.returncode != 0:
            f.fail("e2e", f"playwright install failed: {r.stderr.strip()[-300:]}")
            return
        env = {"E2E_STORE_URL": "disposable-local-store", "E2E_ALLOW_RESET": "1",
               "E2E_USER_EMAIL": "e2e-user@example.test", "E2E_USER_PASSWORD": "synthetic-only", "CI": ""}
        r = sh("npx", "playwright", "test", env=env)
        out = r.stdout + r.stderr
        if r.returncode != 0 or not re.search(r"(?m)^\s*3 passed\b", out):
            f.fail("e2e", f"templates did not produce a green run (rc={r.returncode}): {out.strip()[-600:]}")
        # The latches must refuse to run without the disposable-store variable, and without the reset latch.
        r = sh("npx", "playwright", "test", env={**env, "E2E_STORE_URL": ""})
        if r.returncode == 0 or "E2E_STORE_URL is not set" not in r.stdout + r.stderr:
            f.fail("e2e", "the config did not throw when the disposable-store variable was unset")
        r = sh("npx", "playwright", "test", env={**env, "E2E_ALLOW_RESET": ""})
        if r.returncode == 0 or "E2E_ALLOW_RESET" not in r.stdout + r.stderr:
            f.fail("e2e", "the config did not throw when the reset latch was unset")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Hermetic validation of the kit's browser layer. Reads the kit, writes only to temp directories "
                                             "(--e2e also fills the npm and Playwright browser caches under your home directory).")
    ap.add_argument("--e2e", action="store_true", help="scaffold a throwaway app and run the Playwright templates (network)")
    ap.add_argument("--no-guard", action="store_true", help="skip the git guard test runner")
    ap.add_argument("--no-mutations", action="store_true", help="skip the negative cases")
    ap.add_argument("--only", nargs="+", metavar="CHECK", help="run only these checks (names as printed; also 'mutations' and 'e2e')")
    ap.add_argument("--kit", default=str(Path(__file__).resolve().parent.parent))
    a = ap.parse_args()
    known = [n for n, _ in CHECKS + SLOW] + ["mutations", "e2e"]
    only = set(a.only) if a.only else None
    if only:
        bad = sorted(only - set(known))
        if bad:
            ap.error(f"unknown check {bad}; known: {known}")
        if "guard" in only and a.no_guard:
            ap.error("--only guard conflicts with --no-guard")
        if "mutations" in only and a.no_mutations:
            ap.error("--only mutations conflicts with --no-mutations")
    kit = Path(a.kit).resolve()
    f = run_checks(kit, slow=True, only=only, guard=not a.no_guard)
    if a.no_guard and (only is None or "guard" in only):
        f.skipped.append(("guard", "--no-guard"))
    run_mut = (only is None or "mutations" in only) and not a.no_mutations
    if a.no_mutations and only is None:
        f.skipped.append(("mutations", "--no-mutations"))
    if run_mut:
        before = len(f.failed)
        try:
            run_mutations(kit, f)
        except Exception as e:  # noqa: BLE001  report it; a traceback would drop every result above
            f.fail("mutations", f"the negative cases crashed: {type(e).__name__}: {e}")
        if len(f.failed) == before:
            f.passed.append(f"mutations ({len(mutations())} negative cases)")
    if a.e2e or (only and "e2e" in only):
        before = len(f.failed)
        try:
            run_e2e(kit, f)
        except Exception as e:  # noqa: BLE001
            f.fail("e2e", f"the end-to-end run crashed: {type(e).__name__}: {e}")
        if len(f.failed) == before:
            f.passed.append("e2e")
    for name in f.passed:
        print(f"ok   {name}")
    for name, why in f.skipped:
        print(f"skip {name}: {why}")
    for name, msg in f.failed:
        print(f"FAIL {name}: {msg}")
    print(f"pass={len(f.passed)} fail={len(f.failed)} skip={len(f.skipped)}")
    if not f.passed and not f.failed:
        print("nothing ran: every selected check was skipped or none was selected")
        return 2
    return 0 if not f.failed else 1


if __name__ == "__main__":
    sys.exit(main())
