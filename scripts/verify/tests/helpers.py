import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(VERIFY))
sys.path.insert(0, VERIFY)

from ozverify.cli import main  # noqa: E402

RECORD_FILES = ["ARWEAVE.md", "PRAVILNIK.md", "README.md", "RECENZIJE.md",
                "slijepa-proba.md", "slijepa-proba.pdf", "specifikacija-v01.md",
                "INTERVENCIJE.md", "RECENZIJE-slijepa-proba.md", "site/src/zapisi.json"]


def digest_originals():
    out = {}
    for f in RECORD_FILES:
        with open(os.path.join(REPO, f), "rb") as fh:
            out[f] = hashlib.sha256(fh.read()).hexdigest()
    return out


class TempRepo:
    """Privremena kopija zapisa; izvorne datoteke se nikad ne mijenjaju."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="oz-test-")
        for f in RECORD_FILES:
            os.makedirs(os.path.dirname(os.path.join(self.dir, f)), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, f), os.path.join(self.dir, f))

    def path(self, name):
        return os.path.join(self.dir, name)

    def read(self, name):
        with open(self.path(name), "rb") as f:
            return f.read()

    def write(self, name, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        with open(self.path(name), "wb") as f:
            f.write(data)

    def flip_byte(self, name, offset=None):
        data = bytearray(self.read(name))
        i = len(data) // 2 if offset is None else offset
        data[i] ^= 0x01
        self.write(name, bytes(data))

    def replace(self, name, old, new):
        text = self.read(name).decode("utf-8")
        assert old in text, old
        self.write(name, text.replace(old, new, 1))

    def git(self, *args):
        subprocess.run(["git", "-C", self.dir, "-c", "user.name=t", "-c", "user.email=t@t",
                        "-c", "commit.gpgsign=false", *args], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def run(args, fetcher=None):
    buf = io.StringIO()
    out = io.BytesIO()

    class W:
        buffer = out

        def write(self, s):
            buf.write(s)

        def flush(self):
            pass

    with contextlib.redirect_stdout(W()):
        code = main(args, fetcher)
    return code, out.getvalue().decode("utf-8") + buf.getvalue()
