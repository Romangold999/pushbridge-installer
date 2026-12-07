import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RuntimePortabilityTests(unittest.TestCase):
    def test_customer_runtime_sources_compile(self):
        for relative in (
            "runtime/bridge.py",
            "runtime/setup.py",
        ):
            source = (ROOT / relative).read_text(encoding="utf-8")
            ast.parse(source, filename=relative)

    def test_runtime_does_not_reference_maintainer_identity_or_legacy_token_file(self):
        for relative in ("runtime/bridge.py", "runtime/setup.py", "runtime/push-bridge.yml"):
            source = (ROOT / relative).read_text(encoding="utf-8")
            self.assertNotIn("Romangold999/termux-bridge", source)
            self.assertNotIn("token_from_old", source)
            self.assertNotIn(".config/termux-bridge/config.json", source)

    def test_daemon_uses_customer_configured_repo_and_gh_auth(self):
        source = (ROOT / "runtime/bridge.py").read_text(encoding="utf-8")
        self.assertIn('REPO=cfg.get("repo","")', source)
        self.assertIn('["gh","auth","status","--hostname","github.com"]', source)
        self.assertIn('["gh","api","--hostname","github.com"', source)

    def test_setup_creates_new_device_identity_and_checks_public_repo(self):
        source = (ROOT / "runtime/setup.py").read_text(encoding="utf-8")
        self.assertIn('secrets.token_hex(16)', source)
        self.assertIn('metadata.get("private") is not False', source)
        self.assertIn('NamedTemporaryFile', source)
        self.assertIn('launcher.write_text', source)
        self.assertIn('pushbridge register', source)

    def test_oidc_replay_protection_is_persistent_and_scoped(self):
        source = (ROOT / "runtime/bridge.py").read_text(encoding="utf-8")
        self.assertIn('OIDC_JTI=ROOT+"/oidc-jti.json"', source)
        self.assertIn('writej(OIDC_JTI,persisted)', source)
        self.assertIn('subject mismatch', source)
        self.assertIn('replayed jti (persistent)', source)

    def test_installer_prints_supported_lifecycle_commands(self):
        source = (ROOT / "install.sh").read_text(encoding="utf-8")
        for command in ("pushbridge register", "pushbridge start", "pushbridge status", "pushbridge logs", "pushbridge stop"):
            self.assertIn(command, source)


if __name__ == "__main__":
    unittest.main()
