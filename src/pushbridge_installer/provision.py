"""Create a customer repository from a reviewed, secret-scanned runtime allowlist."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from .payload import build_payload, scan_text


RUNTIME_ALLOWLIST = [
    "runtime/bridge.py",
    "runtime/setup.py",
    "runtime/push-bridge.yml",
    "runtime/agent_loop.py",
    "runtime/rollback-agent-loop.sh",
    "runtime/maintenance.py",
]


class ProvisionError(RuntimeError):
    pass


def _git(args: list[str], cwd: Path) -> None:
    result = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        detail = (result.stderr or result.stdout or "git command failed")[-1200:]
        raise ProvisionError(detail)


def _customer_branch_exists(repo: str) -> bool:
    """Return whether push-bridge exists; recognize a genuinely empty new repo."""
    result = subprocess.run(
        ["gh", "api", f"repos/{repo}/branches/push-bridge"],
        text=True, capture_output=True,
    )
    if result.returncode == 0:
        return True

    detail = (result.stderr or "") + "\n" + (result.stdout or "")
    lowered = detail.lower()
    # GitHub returns HTTP 409 for branch lookups in repositories with no commits.
    if "http 409" in lowered and "git repository is empty" in lowered:
        return False
    # A missing branch in a repository that already has commits is a normal first install.
    if "http 404" in lowered and ("not found" in lowered or "branch" in lowered):
        return False
    raise ProvisionError("Could not verify whether customer branch push-bridge exists: " + detail[-500:])


def provision_runtime(source_root: str | Path, repo: str, user: dict) -> None:
    """Stage only reviewed runtime files and push a new customer branch."""
    if not user.get("login") or not user.get("id"):
        raise ProvisionError("Authenticated GitHub account identity is missing.")
    payload = build_payload(source_root, RUNTIME_ALLOWLIST)

    workflow = payload.pop("runtime/push-bridge.yml")
    payload[".github/workflows/push-bridge.yml"] = workflow
    payload["push-bridge/bridge.py"] = payload.pop("runtime/bridge.py")
    payload["push-bridge/setup.py"] = payload.pop("runtime/setup.py")
    payload["push-bridge/agent_loop.py"] = payload.pop("runtime/agent_loop.py")
    payload["push-bridge/rollback-agent-loop.sh"] = payload.pop("runtime/rollback-agent-loop.sh")
    payload["push-bridge/maintenance.py"] = payload.pop("runtime/maintenance.py")
    payload["push-bridge/command.json"] = json.dumps({
        "version": 1, "id": "idle", "sequence": 0, "status": "idle",
        "command": "", "timeout_seconds": 300,
    }, indent=2)
    payload["push-bridge/result.json"] = json.dumps({
        "version": 1, "status": "idle", "message": "No command has run yet.",
    }, indent=2)
    payload["push-bridge/tunnel-url.txt"] = "https://PENDING-TUNNEL-URL\n"
    payload["README.md"] = (
        "# Personal PushBridge\n\n"
        "Customer-specific event-driven Android Termux bridge.\n\n"
        "This repository is public. Never commit tokens, passwords, private keys, "
        "tunnel credentials or personal data. Commands and results are visible to "
        "repository readers. Shell commands run with Termux app-user permissions; "
        "there is no shell sandbox.\n"
    )

    # Scan the final, exact set of files after generated files and path rewrites.
    for staged_path, staged_content in payload.items():
        scan_text(staged_path, staged_content)

    # Never overwrite an existing customer branch. If a prior attempt completed
    # provisioning, verify its expected files and make the operation idempotent.
    if _customer_branch_exists(repo):
        expected = (
            "push-bridge/bridge.py", "push-bridge/setup.py",
            "push-bridge/agent_loop.py", "push-bridge/maintenance.py",
            ".github/workflows/push-bridge.yml",
        )
        for path in expected:
            check = subprocess.run(
                ["gh", "api", f"repos/{repo}/contents/{path}?ref=push-bridge"],
                text=True, capture_output=True,
            )
            if check.returncode:
                raise ProvisionError(
                    "Customer branch push-bridge already exists but is incomplete; "
                    "refusing to overwrite it automatically."
                )
        return

    with tempfile.TemporaryDirectory(prefix="pushbridge-customer-") as temp:
        work = Path(temp)
        for relative, content in payload.items():
            target = work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        _git(["init", "-b", "push-bridge"], work)
        _git(["config", "user.name", "PushBridge Installer"], work)
        _git(["config", "user.email", f'{user["id"]}+{user["login"]}@users.noreply.github.com'], work)
        _git(["add", "--all"], work)
        _git(["commit", "-m", "Install customer-specific PushBridge runtime"], work)
        _git(["remote", "add", "origin", f"https://github.com/{repo}.git"], work)
        subprocess.run(["gh", "auth", "setup-git"], check=True, capture_output=True, text=True)
        _git(["push", "--set-upstream", "origin", "push-bridge"], work)
