#!/usr/bin/env python3
"""Update README TODO entries for Python files changed from main to dev.

Only entries belonging to changed Python files are regenerated from the
current dev sources.  Entries for all other files are left untouched.
"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
HEADER = "### 📝 Complete TODO List"
ENTRY_RE = re.compile(r"^- \[ \] \*\*(.+):(\d+)\*\* - (.*)$")
TODO_RE = re.compile(r"^\s*#\s*TODO\b(.*)$")


def changed_python_files():
    if os.environ.get("CHANGED_FILES"):
        return [p for p in os.environ["CHANGED_FILES"].splitlines() if p.endswith(".py")]
    subprocess.run(["git", "fetch", "origin", "main"], cwd=ROOT, check=True)
    out = subprocess.check_output(
        ["git", "diff", "--name-only", "origin/main...HEAD", "--", "*.py"],
        cwd=ROOT,
        text=True,
    )
    return [p for p in out.splitlines() if p.endswith(".py")]


def extract_todos(path):
    result = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = TODO_RE.match(line)
        if not match:
            continue
        rest = match.group(1)
        if rest.startswith(":"):
            rest = rest[1:]
        text = rest.strip()
        result.append((lineno, text))
    return result


def main():
    text = README.read_text(encoding="utf-8")
    lines = text.splitlines()
    if HEADER not in lines:
        raise SystemExit(f"Missing section header: {HEADER}")
    header_idx = lines.index(HEADER)

    matches = [i for i, line in enumerate(lines) if ENTRY_RE.match(line)]
    if not matches:
        raise SystemExit("No TODO entries found")
    first, last = min(matches), max(matches)
    for i in range(first, last + 1):
        if not ENTRY_RE.match(lines[i]):
            raise SystemExit(f"Unexpected non-entry line inside TODO block at {i + 1}: {lines[i]!r}")

    entries = []
    for i in range(first, last + 1):
        match = ENTRY_RE.match(lines[i])
        entries.append((match.group(1), int(match.group(2)), match.group(3)))

    changed = changed_python_files()
    changed_set = set(changed)
    print("Changed Python files:", changed)

    kept = [entry for entry in entries if entry[0] not in changed_set]
    print(f"Keeping {len(kept)} unchanged entries; baseline had {len(entries)}")

    additions = []
    for rel_path in changed:
        path = ROOT / rel_path
        if not path.exists():
            print(f"Deleted file (entries removed): {rel_path}")
            continue
        todos = extract_todos(path)
        print(f"{rel_path}: {len(todos)} TODOs")
        for lineno, todo_text in todos:
            additions.append((rel_path, lineno, todo_text))

    merged = kept + additions
    merged.sort(key=lambda item: (item[0], item[1]))

    new_lines = [f"- [ ] **{path}:{lineno}** - {todo_text}" for path, lineno, todo_text in merged]
    lines[first:last + 1] = new_lines

    new_text = "\n".join(lines)
    if text.endswith("\n"):
        new_text += "\n"
    README.write_text(new_text, encoding="utf-8")

    if HEADER not in new_text.splitlines():
        raise SystemExit("Section header was lost")
    print(f"Wrote {len(merged)} entries (removed {len(entries) - len(kept)} old entries, added {len(additions)})")


if __name__ == "__main__":
    main()
