import ast
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RuntimePortabilityTests(unittest.TestCase):
    def test_customer_runtime_sources_compile(self):
        for relative in (
            "runtime/bridge.py",
            "runtime/setup.py",
            "runtime/agent_loop.py",
            "runtime/maintenance.py",
        ):
            source = (ROOT / relative).read_text(encoding="utf-8")
            ast.parse(source, filename=relative)

    def test_installer_repairs_termux_packages_before_using_pkg_or_git(self):
        source = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("apt update", source)
        self.assertNotIn("apt full-upgrade", source)
        self.assertIn("apt install -y git python openssh curl gh", source)
        self.assertNotIn("pkg update", source)
        self.assertNotIn("pkg install", source)
        self.assertIn("curl --version", source)
        self.assertIn("git ls-remote https://github.com/Romangold999/pushbridge-installer.git HEAD", source)
        self.assertLess(source.index("if [[ -e \"$CONFIG\" ]]"), source.index("create-repo"))
        self.assertIn("SSH-ключи PushBridge без config.json", source)

    def test_readme_documents_broken_curl_bootstrap_recovery(self):
        source = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("apt update && apt install --reinstall -y curl libcurl openssl", source)
        self.assertIn("termux-change-repo", source)
        self.assertIn("broken", source.lower())

    def test_workflow_dispatch_is_limited_to_command_file_changes(self):
        source = (ROOT / "runtime/push-bridge.yml").read_text(encoding="utf-8")
        self.assertIn("paths:", source)
        self.assertIn("- push-bridge/command.json", source)
        self.assertIn("id-token: write", source)

    def test_workflow_reads_latest_tunnel_url_and_retries_stale_addresses(self):
        source = (ROOT / "runtime/push-bridge.yml").read_text(encoding="utf-8")
        self.assertIn('ref: ${{ github.sha }}', source)
        self.assertIn('"git", "fetch", "--quiet", "--no-tags", "origin"', source)
        self.assertIn('FETCH_HEAD:push-bridge/tunnel-url.txt', source)
        self.assertIn('for attempt in range(1, 6)', source)
        self.assertIn('retryable_http = {404, 408, 409, 425, 429, 500, 502, 503, 504}', source)

    def test_tunnel_uses_bidirectional_ssh_keepalive(self):
        source = (ROOT / "runtime/bridge.py").read_text(encoding="utf-8")
        self.assertIn('"ServerAliveInterval=15"', source)
        self.assertIn('"ServerAliveCountMax=4"', source)
        self.assertIn('"TCPKeepAlive=yes"', source)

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
        self.assertNotIn('link@proxy.tunnl.gg', source)
        self.assertNotIn('pty.openpty()', source)
        self.assertNotIn('android.intent.action.VIEW', source)
        self.assertNotIn('Проверяю, что tunnl.gg действительно принял этот SSH-ключ', source)
        self.assertNotIn('stable@proxy.tunnl.gg', source)
        self.assertIn('"tunnel_mode": "anonymous"', source)
        self.assertIn('"proxy.tunnl.gg","output=json"', (ROOT / "runtime/bridge.py").read_text(encoding="utf-8"))
        self.assertIn('logs|log)', source)

    def test_oidc_replay_protection_is_persistent_and_scoped(self):
        source = (ROOT / "runtime/bridge.py").read_text(encoding="utf-8")
        self.assertIn('OIDC_JTI=ROOT+"/oidc-jti.json"', source)
        self.assertIn('writej(OIDC_JTI,persisted)', source)
        self.assertIn('subject mismatch', source)
        self.assertIn('replayed jti (persistent)', source)

    def test_generated_launcher_has_valid_bash_syntax(self):
        source = (ROOT / "runtime/setup.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        launcher = None
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "write_text":
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    if node.args[0].value.startswith("#!/data/data/com.termux"):
                        launcher = node.args[0].value
                        break
        self.assertIsNotNone(launcher, "Termux launcher template not found")
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".sh") as script:
            script.write(launcher)
            script.flush()
            result = subprocess.run(["bash", "-n", script.name], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_command_journal_fails_closed_when_corrupt(self):
        spec = importlib.util.spec_from_file_location("pushbridge_daemon_test", ROOT / "runtime/bridge.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            module.JOURNAL = str(ROOT / directory / "journal.json")
            Path(module.JOURNAL).write_text("{broken", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                module.journal()

    def test_command_journal_keeps_replay_history(self):
        spec = importlib.util.spec_from_file_location("pushbridge_daemon_test2", ROOT / "runtime/bridge.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            module.JOURNAL = str(ROOT / directory / "journal.json")
            journal = {"last_sequence": 150, "items": [
                {"id": f"cmd-{i}", "sequence": i, "status": "completed"} for i in range(1, 151)
            ], "active": None}
            module.savejournal(journal)
            self.assertEqual(len(module.journal()["items"]), 150)

    def test_agent_loop_sidecar_compiles_and_exposes_expected_states(self):
        source = (ROOT / "runtime/agent_loop.py").read_text(encoding="utf-8")
        ast.parse(source, filename="runtime/agent_loop.py")
        for status in ("RUNNING", "WAITING_CHATGPT", "WAITING_APPROVAL", "COMPLETED", "NEED_RECOVERY"):
            self.assertIn(status, source)
        self.assertIn("command → result → analysis → next command", source)

    def test_provision_allowlist_contains_all_required_sidecars_and_is_idempotent(self):
        source = (ROOT / "src/pushbridge_installer/provision.py").read_text(encoding="utf-8")
        for path in ("runtime/agent_loop.py", "runtime/rollback-agent-loop.sh", "runtime/maintenance.py"):
            self.assertIn(path, source)
        self.assertIn("refusing to overwrite it automatically", source)

    def test_agent_loop_installed_separately_and_has_scoped_rollback(self):
        setup = (ROOT / "runtime/setup.py").read_text(encoding="utf-8")
        rollback = (ROOT / "runtime/rollback-agent-loop.sh").read_text(encoding="utf-8")
        self.assertIn("agent_loop.py", setup)
        self.assertIn("pushbridge-agent", setup)
        self.assertIn("rollback-agent-loop", setup)
        self.assertIn("pushbridge-maintenance", setup)
        self.assertIn('rm -f "$APP/agent_loop.py" "$APP/rollback-agent-loop.sh" "$BIN" "$ROLLBACK_BIN"', rollback)
        self.assertNotIn('rm -rf "$HOME/.config/pushbridge"', rollback)
        self.assertNotIn("kill ", rollback)

    def test_maintenance_uninstall_keeps_remote_repo_and_uses_recovery_backup(self):
        source = (ROOT / "runtime/maintenance.py").read_text(encoding="utf-8")
        ast.parse(source, filename="runtime/maintenance.py")
        self.assertIn("pushbridge-uninstall-backups", source)
        self.assertIn("GitHub repository retained", source)
        self.assertIn("REMOVE PUSHBRIDGE", source)
        self.assertIn("def repair(source)", source)
        self.assertIn("Could not safely extract", source)

    def test_installer_prints_supported_lifecycle_commands(self):
        source = (ROOT / "install.sh").read_text(encoding="utf-8")
        for command in ("pushbridge start", "pushbridge status", "pushbridge logs", "pushbridge stop"):
            self.assertIn(command, source)
        self.assertNotIn("pushbridge register", source)
        self.assertIn("start_pushbridge", source)


if __name__ == "__main__":
    unittest.main()
