import hashlib
import os


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:  # izvorni bajtovi, bez normalizacije
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_text(path: str) -> str:
    with open(path, "rb") as f:
        return f.read().decode("utf-8")


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def exists(root: str, name: str) -> bool:
    return os.path.isfile(os.path.join(root, name))
