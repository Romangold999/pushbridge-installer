#!/usr/bin/env python3
"""Initialize a customer's isolated local PushBridge identity and config."""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
from pathlib import Path

ROOT = Path.home() / ".config" / "pushbridge"
APP = Path.home() / ".local" / "share" / "pushbridge"
KEY = Path.home() / ".ssh" / "pushbridge_ed25519"
KNOWN = ROOT / "known_hosts"
CONFIG = ROOT / "config.json"
HOST_KEY = "proxy.tunnl.gg ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN3HFkIcqgWI6Sa1E31KiUbcfcrX/5MZl4LnaQnUYL8K"
EXPECTED_FINGERPRINT = "SHA256:5uQ6VobmUpY4wyMmm5jnAwFtt3aX06WYDDM4ER+2WUw"


def run(args: list[str], *, input_text: str | None = None) -> str:
    result = subprocess.run(args, input=input_text, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "command failed")[-1000:])
    return result.stdout.strip()


def initialize(repo: str, branch: str = "push-bridge") -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Repository must be owner/name.")
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", branch) or ".." in branch.split("/"):
        raise ValueError("Invalid branch name.")
    for binary in ("gh", "ssh", "ssh-keygen"):
        if not shutil.which(binary):
            raise RuntimeError(f"Required command missing: {binary}")
    run(["gh", "auth", "status", "--hostname", "github.com"])
    metadata = json.loads(run(["gh", "api", f"repos/{repo}"]))
    if metadata.get("private") is not False or metadata.get("visibility") != "public":
        raise RuntimeError("Customer repository is not confirmed PUBLIC; setup stopped.")

    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(ROOT, 0o700)
    APP.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(APP, 0o700)
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(KEY.parent, 0o700)

    if CONFIG.exists():
        existing = json.loads(CONFIG.read_text(encoding="utf-8"))
        if existing.get("repo") != repo:
            raise RuntimeError("A different PushBridge identity already exists here; refusing to overwrite it.")
        raise RuntimeError("This PushBridge identity is already initialized; use the update command.")

    if KEY.exists() or Path(str(KEY) + ".pub").exists():
        raise RuntimeError("A key already exists at the PushBridge key path; refusing to reuse it.")

    run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(KEY)])
    os.chmod(KEY, 0o600)
    os.chmod(Path(str(KEY) + ".pub"), 0o644)

    fingerprint = run(["ssh-keygen", "-lf", "-", "-E", "sha256"], input_text=HOST_KEY + "\n")
    if EXPECTED_FINGERPRINT not in fingerprint:
        KEY.unlink(missing_ok=True)
        Path(str(KEY) + ".pub").unlink(missing_ok=True)
        raise RuntimeError("Pinned tunnl.gg host key fingerprint mismatch.")

    KNOWN.write_text(HOST_KEY + "\n", encoding="utf-8")
    os.chmod(KNOWN, 0o600)
    config = {
        "version": 1,
        "repo": repo,
        "branch": branch,
        "device_id": secrets.token_hex(16),
        "ssh_key": str(KEY),
        "known_hosts": str(KNOWN),
        "tunnel_url": None,
    }
    temporary = Path(str(CONFIG) + ".tmp")
    temporary.write_text(json.dumps(config, indent=2), encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(CONFIG)

    daemon_source = Path(__file__).with_name("bridge.py")
    if not daemon_source.is_file():
        raise RuntimeError("Portable daemon file is missing beside setup.py.")
    daemon_target = APP / "bridge.py"
    daemon_target.write_text(daemon_source.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(daemon_target, 0o700)
    return config


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize a customer-owned PushBridge identity.")
    parser.add_argument("--repo", required=True, help="Customer's PUBLIC GitHub repository owner/name")
    parser.add_argument("--branch", default="push-bridge")
    args = parser.parse_args()
    try:
        config = initialize(args.repo, args.branch)
    except Exception as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print("Customer-local PushBridge identity initialized.")
    print("Repository:", config["repo"])
    print("Device ID:", config["device_id"])
    print("Private SSH key remains on this device:", config["ssh_key"])
    print("Next: register this new public key with tunnl.gg.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
