#!/usr/bin/env python3
"""brain.py - stdlib-only helper for a second-brain-memory vault.

  context   print the session-start bundle within a character budget (for a SessionStart hook)
  check     report size and hygiene problems; read-only
  compact   move old '## ' entries of one companion file into archive/ verbatim (dry run unless --apply)
  selftest  run the built-in tests in a temp folder

Options: --vault PATH (default: current folder), --dir NAME (companion folder, default: companion).
Optional <vault>/<dir>/brain.json overrides file names and limits, e.g.
  {"files": {"rules": "Kurallar.md"}, "limits": {"threads": 6000}}
"""
import argparse, datetime, hashlib, json, os, re, sys, tempfile

FILES = {"core": "Core.md", "rules": "Rules.md", "last": "Last-Session.md", "threads": "Threads.md",
         "journal": "Journal.md", "decisions": "Decisions.md", "detail": "Rules-detail.md"}
LIMITS = {"core": 4000, "rules": 2500, "last": 6000, "threads": 8000, "journal": 1500}
LOAD_ORDER = ["core", "rules", "last", "threads", "journal"]
DECISION = re.compile(r"^\s*[-*]?\s*\**\s*(Decided|Decision|Karar)\b", re.I)
DATED = re.compile(r"\d{4}-\d{2}-\d{2}")


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def load_config(cdir):
    files, limits = dict(FILES), dict(LIMITS)
    cfg = os.path.join(cdir, "brain.json")
    if os.path.exists(cfg):
        data = json.loads(read(cfg))
        files.update(data.get("files", {}))
        limits.update(data.get("limits", {}))
    return files, limits


def sections(text):
    """Split into (preamble, [section, ...]); each section starts at a '## ' line. Joining gives text back."""
    parts = re.split(r"(?m)^(?=## )", text)
    if parts and not parts[0].startswith("## "):
        return parts[0], parts[1:]
    return "", parts


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def cmd_context(cdir, files, limits, out):
    warn = []
    for key in LOAD_ORDER:
        path = os.path.join(cdir, files[key])
        if not os.path.exists(path):
            continue
        text = read(path)
        if key == "journal":  # newest entry only; newest on top
            pre, secs = sections(text)
            text = secs[0] if secs else pre
        limit = limits[key]
        out.write(f"\n[{files[key]}]\n")
        if len(text) > limit:
            out.write(text[:limit] + f"\n[clipped: {limit} of {len(text)} chars; read {path}]\n")
            warn.append(f"{files[key]} is {len(text)} chars (limit {limit}): run brain.py check / compact")
        else:
            out.write(text)
    if warn:
        out.write("\nMemory hygiene: " + "; ".join(warn) + "\n")


def cmd_check(vault, cdir, files, limits, out):
    problems = []
    for key, limit in limits.items():
        path = os.path.join(cdir, files[key])
        if os.path.exists(path) and len(read(path)) > limit:
            problems.append(f"{files[key]}: {len(read(path))} chars, limit {limit}")
    rules = os.path.join(cdir, files["rules"])
    if os.path.exists(rules):
        seen = {}
        for n, line in enumerate(read(rules).splitlines(), 1):
            if not line.startswith("- "):
                continue
            if len(line) > 220:
                problems.append(f"{files['rules']}:{n}: rule longer than one line; move the reason to {files['detail']}")
            if not DATED.search(line):
                problems.append(f"{files['rules']}:{n}: rule has no date")
            body = re.sub(r"^-\s*(\d{4}-\d{2}-\d{2})?\s*(\([^)]*\))?:?\s*", "", line).strip().lower()
            if body in seen:
                problems.append(f"{files['rules']}:{n}: duplicate of line {seen[body]}")
            seen.setdefault(body, n)
    kdir = os.path.join(vault, "knowledge")
    for root, _, names in os.walk(kdir):
        for name in names:
            p = os.path.join(root, name)
            if name.endswith(".md") and name != "index.md" and not re.search(r"sources|kaynak|\[\[|\]\(|https?://", read(p), re.I):
                problems.append(f"{os.path.relpath(p, vault)}: knowledge note without sources")
    out.write("\n".join(problems) + "\n" if problems else "ok: no problems found\n")
    return 1 if problems else 0


def cmd_compact(cdir, files, name, keep, apply, out, today=None):
    path = os.path.join(cdir, files.get(name, name))
    text = read(path)
    pre, secs = sections(text)
    kept, moved = secs[:keep], secs[keep:]
    if not moved:
        out.write(f"nothing to move: {len(secs)} entries, keep {keep}\n")
        return 0
    month = (today or datetime.date.today()).strftime("%Y-%m")
    stem = os.path.splitext(os.path.basename(path))[0]
    arch = os.path.join(cdir, "archive", f"{stem}-{month}.md")
    out.write(f"move {len(moved)} of {len(secs)} entries -> {arch}\n")
    if not apply:
        out.write("dry run; add --apply to write\n")
        return 0
    os.makedirs(os.path.dirname(arch), exist_ok=True)
    old = read(arch) if os.path.exists(arch) else f"# Archive: {os.path.basename(path)}\n\nMoved verbatim; nothing deleted.\n"
    blocks = "".join(f'\n<!-- brain-archive {{"from": "{os.path.basename(path)}", "sha": "{sha(s)}"}} -->\n'
                     f"{s if s.endswith(chr(10)) else s + chr(10)}<!-- /brain-archive -->\n" for s in moved)
    write_atomic(arch, old + blocks)
    saved = read(arch)  # verify before trimming the source
    if not all(s in saved for s in moved):
        out.write("archive verification failed; source left unchanged\n")
        return 2
    dec_path = os.path.join(cdir, files["decisions"])
    dec = read(dec_path) if os.path.exists(dec_path) else "# Decisions\n\nAppend-only; copied from archived entries.\n"
    add = ""
    for s in moved:
        lines = [l for l in s.splitlines() if DECISION.match(l) and f"<!-- d:{sha(l)} -->" not in dec + add]
        if lines:
            add += f"\n## {s.splitlines()[0][3:].strip()}\nArchive: {os.path.relpath(arch, cdir)}\n"
            add += "".join(f"<!-- d:{sha(l)} -->\n{l}\n" for l in lines)
    if add:
        write_atomic(dec_path, dec + add)
    write_atomic(path, pre + "".join(kept))
    out.write("done\n")
    return 0


def selftest():
    import io
    with tempfile.TemporaryDirectory() as vault:
        cdir = os.path.join(vault, "companion")
        os.makedirs(cdir)
        last = "# Last session\n\n" + "".join(
            f"## 2026-01-{d:02d} 10:00 · task {d} · abcd{d:04d}\n- Done: thing {d}.\n- Decided: keep plan {d}.\n\n"
            for d in range(9, 0, -1))
        write_atomic(os.path.join(cdir, "Last-Session.md"), last)
        write_atomic(os.path.join(cdir, "Rules.md"), "# Rules\n- 2026-01-01 (user): Be brief.\n- Be brief.\n- " + "x" * 300 + "\n")
        files, limits = load_config(cdir)
        o = io.StringIO()
        assert cmd_compact(cdir, files, "last", 3, False, o) == 0
        assert read(os.path.join(cdir, "Last-Session.md")) == last, "dry run must not write"
        day = datetime.date(2026, 2, 1)
        assert cmd_compact(cdir, files, "last", 3, True, o, today=day) == 0
        now = read(os.path.join(cdir, "Last-Session.md"))
        arch = read(os.path.join(cdir, "archive", "Last-Session-2026-02.md"))
        pre, secs = sections(last)
        assert now == pre + "".join(secs[:3]), "kept part must be byte-identical"
        assert all(s in arch for s in secs[3:]), "every moved entry must be in the archive verbatim"
        dec = read(os.path.join(cdir, "Decisions.md"))
        assert dec.count("- Decided: keep plan 1.") == 1
        cmd_compact(cdir, files, "last", 1, True, o, today=day)  # second pass appends, no duplicate decisions
        dec2 = read(os.path.join(cdir, "Decisions.md"))
        assert dec2.count("- Decided: keep plan 1.") == 1 and "- Decided: keep plan 8." in dec2
        assert "## 2026-01-09" in read(os.path.join(cdir, "Last-Session.md"))
        o = io.StringIO()
        assert cmd_check(vault, cdir, files, limits, o) == 1
        report = o.getvalue()
        assert "no date" in report and "longer than one line" in report and "duplicate" in report
        write_atomic(os.path.join(cdir, "Threads.md"), "# Threads\n" + "y" * 9000)
        o = io.StringIO()
        cmd_context(cdir, files, limits, o)
        assert "[clipped: 8000 of" in o.getvalue() and "Memory hygiene:" in o.getvalue()
    print("selftest ok")
    return 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a legacy code page
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["context", "check", "compact", "selftest"])
    ap.add_argument("file", nargs="?", help="compact: core|rules|last|threads|journal or a file name")
    ap.add_argument("--vault", default=".")
    ap.add_argument("--dir", default="companion")
    ap.add_argument("--keep", type=int, default=5, help="compact: newest entries to keep (default 5)")
    ap.add_argument("--apply", action="store_true", help="compact: write changes (default is a dry run)")
    a = ap.parse_args(argv)
    if a.command == "selftest":
        return selftest()
    cdir = os.path.join(a.vault, a.dir)
    files, limits = load_config(cdir)
    if a.command == "context":
        return cmd_context(cdir, files, limits, sys.stdout) or 0
    if a.command == "check":
        return cmd_check(a.vault, cdir, files, limits, sys.stdout)
    if not a.file:
        ap.error("compact needs a file, e.g. compact last --keep 5")
    return cmd_compact(cdir, files, a.file, a.keep, a.apply, sys.stdout)


if __name__ == "__main__":
    sys.exit(main())
