import os
import difflib

SKIP_DIRS = {"__pycache__", "node_modules", ".git", ".agent", "venv", ".venv", ".env"}
SKIP_EXT = {".pyc", ".pyo", ".so", ".dylib", ".jpg", ".png", ".gif", ".pdf", ".zip", ".gz"}

_active_project_dir = None


def set_project_dir(path):
    global _active_project_dir
    _active_project_dir = os.path.abspath(path)


def get_project_dir():
    return _active_project_dir


def safe_path(path):
    if not _active_project_dir:
        raise Exception("No project selected")
    full = os.path.abspath(os.path.join(_active_project_dir, path) if not os.path.isabs(path) else path)
    if not full.startswith(_active_project_dir):
        raise Exception(f"Access denied: {full}")
    return full


def write_file(path, content):
    p = safe_path(path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(content)
    return f"File written: {p}"


def read_file(path):
    with open(safe_path(path), "r") as f:
        return f.read()


def edit_file(path, edits):
    p = safe_path(path)
    with open(p, "r") as f:
        content = f.read()
    applied, failed = 0, []
    for e in edits:
        old, new = e.get("old", ""), e.get("new", "")
        if old in content:
            content = content.replace(old, new, 1)
            applied += 1
        else:
            lines = content.split("\n")
            old_lines = old.strip().split("\n")
            best_r, best_i = 0, -1
            for i in range(len(lines) - len(old_lines) + 1):
                chunk = "\n".join(lines[i:i + len(old_lines)])
                r = difflib.SequenceMatcher(None, old.strip(), chunk.strip()).ratio()
                if r > best_r:
                    best_r, best_i = r, i
            if best_r > 0.7 and best_i >= 0:
                content = content.replace("\n".join(lines[best_i:best_i + len(old_lines)]), new, 1)
                applied += 1
            else:
                failed.append(old[:60])
    with open(p, "w") as f:
        f.write(content)
    r = f"Edited {p}: {applied} applied"
    if failed:
        r += f", {len(failed)} failed"
    return r


def list_files(path="."):
    return os.listdir(safe_path(path))


def get_file_map():
    if not _active_project_dir:
        return ""
    lines = []
    for root, dirs, files in os.walk(_active_project_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if any(f.endswith(e) for e in SKIP_EXT):
                continue
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, _active_project_dir)
            try:
                with open(fp, "r") as fh:
                    lines.append(f"  {rel} — {fh.readline().strip()[:80]}")
            except Exception:
                lines.append(f"  {rel}")
    return "\n".join(lines)


def get_relevant_files(query="", max_chars=30000):
    if not _active_project_dir:
        return ""
    all_files = []
    for root, dirs, files in os.walk(_active_project_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if any(f.endswith(e) for e in SKIP_EXT):
                continue
            fp = os.path.join(root, f)
            try:
                if os.path.getsize(fp) > 50000:
                    continue
                with open(fp, "r") as fh:
                    all_files.append((os.path.relpath(fp, _active_project_dir), fh.read(5000)))
            except Exception:
                pass
    words = set(query.lower().split()) if query else set()

    def score(item):
        rel, content = item
        s = sum(10 for w in words if w in rel.lower()) + sum(5 for w in words if w in content.lower()[:500])
        if rel.endswith(("main.py", "app.py", "README.md", "requirements.txt")):
            s += 3
        return -s

    all_files.sort(key=score)
    ctx, total = [], 0
    for rel, content in all_files:
        chunk = f"--- {rel} ---\n{content}"
        if total + len(chunk) > max_chars:
            break
        ctx.append(chunk)
        total += len(chunk)
    return "\n\n".join(ctx)


def scan_imports():
    if not _active_project_dir:
        return []
    stdlib = {"os", "sys", "json", "re", "math", "datetime", "time", "random", "collections",
              "itertools", "functools", "pathlib", "typing", "subprocess", "threading", "logging",
              "unittest", "io", "copy", "hashlib", "base64", "urllib", "http", "csv", "sqlite3",
              "dataclasses", "contextlib", "argparse", "shutil", "glob", "abc", "tempfile", "enum"}
    imports, local = set(), set()
    for root, dirs, files in os.walk(_active_project_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".py"):
                local.add(f[:-3])
                try:
                    with open(os.path.join(root, f)) as fh:
                        for line in fh:
                            l = line.strip()
                            if l.startswith("import "):
                                imports.add(l.split()[1].split(".")[0])
                            elif l.startswith("from ") and "import" in l:
                                imports.add(l.split()[1].split(".")[0])
                except Exception:
                    pass
        for d in dirs:
            local.add(d)
    return sorted(imports - stdlib - local)
