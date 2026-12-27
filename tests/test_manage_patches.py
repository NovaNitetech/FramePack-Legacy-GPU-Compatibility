import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from scripts.manage_patches import load_patch, run, TARGETS


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name, target in TARGETS.items():
            path = self.root / target
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
            patch = load_patch(self.root, name)
            prefix = b"def attn_varlen_func():\n    if True:\n" if name == "attention" else b"def save_bcthw_as_mp4():\n"
            path.write_bytes(prefix + patch.old)
        self.originals = {n: self.patch(n).path.read_bytes() for n in TARGETS}

    def patch(self, name):
        return load_patch(self.root, name)

    def invoke(self, action, selection="all"):
        with contextlib.redirect_stdout(io.StringIO()):
            run(self.root, action, selection)

    def test_roundtrip(self):
        self.invoke("apply")
        for name in TARGETS:
            p = self.patch(name)
            self.assertEqual(p.inspect(), "managed")
            self.assertEqual(p.backup.read_bytes(), self.originals[name])
        self.invoke("restore")
        for name in TARGETS:
            p = self.patch(name)
            self.assertEqual(p.path.read_bytes(), self.originals[name])
            self.assertFalse(p.backup.exists())

    def test_idempotent(self):
        self.invoke("apply")
        self.invoke("apply")
        self.invoke("restore")
        self.invoke("restore")

    def test_status_read_only(self):
        self.invoke("status")
        for name in TARGETS:
            p = self.patch(name)
            self.assertEqual(p.path.read_bytes(), self.originals[name])
            self.assertFalse(p.backup.exists())

    def test_independent_selection(self):
        self.invoke("apply", "export")
        self.assertEqual(self.patch("attention").inspect(), "original")
        self.assertEqual(self.patch("export").inspect(), "managed")

    def test_crlf_roundtrip(self):
        p = self.patch("attention")
        original = p.path.read_bytes().replace(b"\n", b"\r\n")
        p.path.write_bytes(original)
        self.invoke("apply", "attention")
        self.assertNotIn(b"\n", p.path.read_bytes().replace(b"\r\n", b""))
        self.invoke("restore", "attention")
        self.assertEqual(p.path.read_bytes(), original)

    def test_manual_patch_not_adopted(self):
        p = self.patch("attention")
        p.path.write_bytes(p.change(p.path.read_bytes()))
        manual = p.path.with_suffix(".py.bak")
        manual.write_bytes(b"manual backup")
        self.invoke("apply", "attention")
        self.assertEqual(p.inspect(), "already-patched-unmanaged")
        self.assertFalse(p.backup.exists())
        with self.assertRaises(ValueError):
            self.invoke("restore", "attention")
        self.assertEqual(manual.read_bytes(), b"manual backup")

    def test_preflight_all_before_mutation(self):
        self.patch("export").path.write_bytes(b"# unknown source\n")
        with self.assertRaises(ValueError):
            self.invoke("apply")
        self.assertEqual(self.patch("attention").inspect(), "original")

    def test_ambiguous_match(self):
        p = self.patch("attention")
        p.path.write_bytes(p.path.read_bytes() * 2)
        with self.assertRaises(ValueError):
            self.invoke("apply", "attention")
        self.assertFalse(p.backup.exists())

    def test_collision(self):
        p = self.patch("export")
        p.backup.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            self.invoke("apply", "export")
        self.assertEqual(p.backup.read_bytes(), b"existing")

    def test_restore_refuses_unrelated_edits(self):
        self.invoke("apply")
        p = self.patch("export")
        p.path.write_bytes(p.path.read_bytes() + b"# later edit\n")
        with self.assertRaises(ValueError):
            self.invoke("restore")
        self.assertEqual(self.patch("attention").inspect(), "managed")
        self.assertTrue(p.backup.exists())

    def test_syntax_preflight(self):
        p = self.patch("export")
        p.path.write_bytes(p.path.read_bytes() + b"def invalid syntax\n")
        with self.assertRaises(SyntaxError):
            self.invoke("apply")
        self.assertEqual(self.patch("attention").inspect(), "original")

    def test_missing_target(self):
        self.patch("export").path.unlink()
        with self.assertRaises(ValueError):
            self.invoke("apply")
        self.assertEqual(self.patch("attention").inspect(), "original")


if __name__ == "__main__":
    unittest.main()
