import subprocess
from typing import List, Optional


def git(root: str, *args: str) -> Optional[str]:
    try:
        p = subprocess.run(["git", "-C", root, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8", "replace")


def git_bytes(root: str, *args: str) -> Optional[bytes]:
    try:
        p = subprocess.run(["git", "-C", root, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def is_repo(root: str) -> bool:
    out = git(root, "rev-parse", "--is-inside-work-tree")
    return out is not None and out.strip() == "true"


def is_shallow(root: str) -> bool:
    out = git(root, "rev-parse", "--is-shallow-repository")
    return out is not None and out.strip() == "true"


def commits_touching(root: str, path: str) -> List[str]:
    out = git(root, "log", "--format=%H", "--", path)
    return [l for l in (out or "").split() if l]


def show(root: str, rev: str, path: str) -> Optional[bytes]:
    return git_bytes(root, "show", f"{rev}:{path}")
