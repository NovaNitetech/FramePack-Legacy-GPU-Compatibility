"""Guarded, reversible source patches for a separately installed FramePack."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
from dataclasses import dataclass

PATCH_DIR = Path(__file__).resolve().parents[1] / "patches"
TARGETS = {
    "attention": "diffusers_helper/models/hunyuan_video_packed.py",
    "export": "diffusers_helper/utils.py",
}


@dataclass(frozen=True)
class Patch:
    name: str
    path: Path
    old: bytes
    new: bytes

    @property
    def backup(self) -> Path:
        return self.path.with_suffix(".py.novanite.bak")

    def blocks(self, data: bytes) -> tuple[bytes, bytes]:
        if b"\r\n" in data:
            return tuple(b.replace(b"\n", b"\r\n") for b in (self.old, self.new))
        return self.old, self.new

    def change(self, data: bytes) -> bytes:
        old, new = self.blocks(data)
        if data.count(old) != 1 or new in data:
            raise ValueError(f"{self.name}: expected original block exactly once")
        result = data.replace(old, new, 1)
        compile(result, str(self.path), "exec")
        return result

    def inspect(self) -> str:
        data = self.path.read_bytes()
        old, new = self.blocks(data)
        if self.backup.exists():
            base = self.backup.read_bytes()
            try:
                expected = self.change(base)
            except (ValueError, SyntaxError):
                return "conflicting-backup"
            return "managed" if data == expected else "conflicting-backup"
        if data.count(new) == 1 and data.count(old) == (1 if old in new else 0):
            return "already-patched-unmanaged"
        if data.count(old) == 1 and new not in data:
            return "original"
        return "unsupported"


def load_patch(root: Path, name: str) -> Patch:
    lines = (PATCH_DIR / f"{name}.patch").read_bytes().replace(b"\r\n", b"\n").splitlines(keepends=True)
    target = TARGETS[name]
    if lines[:2] != [f"--- a/{target}\n".encode(), f"+++ b/{target}\n".encode()]:
        raise ValueError(f"{name}: unexpected patch target")
    if len(lines) < 4 or not lines[2].startswith(b"@@") or any(
        line[:1] not in (b" ", b"+", b"-") for line in lines[3:]
    ):
        raise ValueError(f"{name}: expected a single unified diff hunk")
    old = b"".join(line[1:] for line in lines[3:] if line[:1] != b"+")
    new = b"".join(line[1:] for line in lines[3:] if line[:1] != b"-")
    path = root / target
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError(f"{name}: missing or unsafe target: {path}")
    if not old or old == new:
        raise ValueError(f"{name}: invalid patch contents")
    return Patch(name, path, old, new)


def atomic_write(path: Path, data: bytes) -> None:
    fd, filename = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    tmp = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def run(root: Path, action: str, selection: str) -> None:
    root = root.resolve(strict=True)
    patches = [load_patch(root, n) for n in TARGETS if selection in ("all", n)]
    plans = []
    for patch in patches:
        state = patch.inspect()
        print(f"{patch.name}: {state}")
        if action == "status":
            continue
        if action == "apply":
            if state in ("managed", "already-patched-unmanaged"):
                continue
            if state != "original":
                raise ValueError(f"{patch.name}: refusing to apply ({state})")
            original = patch.path.read_bytes()
            plans.append((patch, original, patch.change(original)))
        elif action == "restore":
            if state == "original":
                continue
            if state != "managed":
                raise ValueError(f"{patch.name}: refusing to restore ({state})")
            original = patch.backup.read_bytes()
            compile(original, str(patch.path), "exec")
            plans.append((patch, patch.change(original), original))

    for patch, expected, replacement in plans:
        if patch.path.read_bytes() != expected:
            raise ValueError(f"{patch.name}: target changed during operation")
        if action == "apply":
            with patch.backup.open("xb") as stream:
                stream.write(expected)
                stream.flush()
                os.fsync(stream.fileno())
            atomic_write(patch.path, replacement)
        else:
            if patch.backup.read_bytes() != replacement:
                raise ValueError(f"{patch.name}: backup changed during operation")
            atomic_write(patch.path, replacement)
            patch.backup.unlink()
        print(f"{patch.name}: {action} completed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "apply", "restore"))
    parser.add_argument("--framepack-root", type=Path, required=True)
    parser.add_argument("--patch", choices=("all", *TARGETS), default="all")
    args = parser.parse_args()
    try:
        run(args.framepack_root, args.action, args.patch)
    except (OSError, ValueError, SyntaxError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
