import tempfile
import unittest
from pathlib import Path

from pushbridge_installer.payload import PayloadError, build_payload, scan_text


class PayloadTests(unittest.TestCase):
    def test_only_explicit_allowlist_is_staged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print('safe')", encoding="utf-8")
            (root / ".env").write_text("API_KEY=not-for-upload-123", encoding="utf-8")
            result = build_payload(root, ["main.py"])
            self.assertEqual(list(result), ["main.py"])
            self.assertNotIn(".env", result)

    def test_secret_in_allowlisted_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.py").write_text('token = "ghp_abcdefghijklmnopqrstuvwxyz123456"', encoding="utf-8")
            with self.assertRaises(PayloadError):
                build_payload(root, ["config.py"])

    def test_private_and_runtime_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in [".env", "id_ed25519", "secrets/token.txt", "push-bridge/runtime/state.json", "../outside.py"]:
                with self.subTest(path=path), self.assertRaises(PayloadError):
                    build_payload(root, [path])

    def test_workflow_files_are_allowed_by_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workflow = root / ".github" / "workflows"
            workflow.mkdir(parents=True)
            (workflow / "dispatch.yml").write_text("name: dispatch\\n", encoding="utf-8")
            self.assertIn(".github/workflows/dispatch.yml", build_payload(root, [".github/workflows/dispatch.yml"]))

    def test_symlink_sources_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root.parent / (root.name + "-outside.txt")
            outside.write_text("safe", encoding="utf-8")
            try:
                (root / "link.txt").symlink_to(outside)
                with self.assertRaises(PayloadError):
                    build_payload(root, ["link.txt"])
            finally:
                outside.unlink(missing_ok=True)

    def test_empty_allowlist_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PayloadError):
                build_payload(tmp, [])

    def test_private_key_block_is_rejected(self):
        with self.assertRaises(PayloadError):
            scan_text("key.txt", "-----BEGIN OPENSSH PRIVATE KEY-----")


if __name__ == "__main__":
    unittest.main()
