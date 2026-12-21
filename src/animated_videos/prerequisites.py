"""External command execution with retained failure diagnostics."""

import shutil
import subprocess
from pathlib import Path


def tool_path(name):
    resolved = shutil.which(name)
    if resolved is None:
        raise ValueError(f"Required executable is not on PATH: {name}")
    return resolved


def run_logged(command, log_path):
    log_path = Path(log_path)
    with log_path.open("w", encoding="utf-8") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
        raise ValueError(f"Command failed ({result.returncode}); see {log_path}\n{tail}")
