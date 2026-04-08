import subprocess
from tools.file_tools import get_project_dir
from core.config import get_config


def is_allowed(cmd):
    allowed = get_config().get("allowed_commands", [])
    return any(cmd.startswith(c) for c in allowed)


def run_command(cmd):
    if not is_allowed(cmd):
        raise Exception(f"Command not allowed: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60, cwd=get_project_dir() or ".")
    return {"stdout": result.stdout, "stderr": result.stderr, "returncode": result.returncode}


def install_packages(packages):
    if not packages:
        return "Nothing to install."
    results = []
    for pkg in packages:
        r = run_command(f"pip install {pkg}")
        results.append(f"  [{'✓' if r['returncode'] == 0 else '✗'}] {pkg}")
    return "\n".join(results)
