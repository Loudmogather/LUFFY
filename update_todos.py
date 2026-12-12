import re
import subprocess
from pathlib import Path

ROOT = Path.cwd()
README = ROOT / "README.md"
TITLE = "### 📝 Complete TODO List"
ENTRY_RE = re.compile(r"^- \[ \] \*\*(?P<path>.+):(?P<line>\d+)\*\* - (?P<text>.*)$")
TODO_RE = re.compile(r"^[ \t]*#[ \t]*TODO(?:[ \t]*:)?[ \t]*(?P<text>.*)$")
CHANGED = {
    "luffy/deepscaler/utils.py",
    "luffy/verl/verl/protocol.py",
}

def extract(text):
    return [
        (lineno, match.group("text").rstrip())
        for lineno, line in enumerate(text.splitlines(), 1)
        if (match := TODO_RE.match(line))
    ]

all_todos = {}
for path in ROOT.rglob("*.py"):
    if ".git" not in path.parts:
        rel = path.relative_to(ROOT).as_posix()
        try:
            all_todos[rel] = extract(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            pass
print(f"Scanned {len(all_todos)} Python files; {sum(map(len, all_todos.values()))} TODO lines")

readme = README.read_bytes().decode("utf-8")
records = []
for line in readme.splitlines():
    match = ENTRY_RE.match(line.rstrip("\r"))
    if match:
        records.append({
            "path": match.group("path"),
            "line": int(match.group("line")),
            "text": match.group("text"),
        })
before = len(records)
records = [r for r in records if r["path"] not in CHANGED]
for path in sorted(CHANGED):
    for lineno, text in all_todos[path]:
        records.append({"path": path, "line": lineno, "text": text})
records.sort(key=lambda r: (r["path"], r["line"]))

title_pos = readme.index(TITLE)
title_end = readme.index("\n", title_pos) + 1
next_heading = re.search(r"(?m)^## ", readme[title_end:])
section_end = title_end + next_heading.start() if next_heading else len(readme)
section = readme[title_end:section_end]
lines = section.splitlines(keepends=True)
indexes = [i for i, line in enumerate(lines) if ENTRY_RE.match(line.rstrip("\r\n"))]
first, last = indexes[0], indexes[-1]
newline = "\r\n" if "\r\n" in section else "\n"
block = "".join(
    f"- [ ] **{r['path']}:{r['line']}** - {r['text']}{newline}"
    for r in records
)
new_readme = readme[:title_end] + "".join(lines[:first]) + block + "".join(lines[last + 1:]) + readme[section_end:]
if new_readme != readme:
    README.write_bytes(new_readme.encode("utf-8"))
print(f"TODO entries: {before} -> {len(records)}")
for path in sorted(CHANGED):
    print(path, all_todos[path])
subprocess.run(["git", "diff", "--", "README.md"], check=False)

original_records = []
for line in readme.splitlines():
    m = ENTRY_RE.match(line.rstrip("\r"))
    if m:
        original_records.append((m.group("path"), int(m.group("line")), m.group("text").rstrip()))
old_by_path = {}
for path, line, text in original_records:
    old_by_path.setdefault(path, []).append((line, text))
for path in sorted(set(old_by_path) | set(all_todos)):
    if path in CHANGED:
        continue
    old = old_by_path.get(path, [])
    new = all_todos.get(path, [])
    if old != new:
        print("UNCHANGED BASELINE DIFF", path)
        print("  README:", old)
        print("  CODE  :", new)
