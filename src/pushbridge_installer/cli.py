"""GitHub CLI based customer provisioning commands."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .provision import provision_runtime


class InstallerError(RuntimeError):
    """Expected setup or GitHub CLI failure."""


def _run(command: list[str], *, capture: bool = True) -> str:
    try:
        result = subprocess.run(
            command,
            check=False,
            text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
        )
    except FileNotFoundError:
        raise InstallerError(
            f"Required command not found: {command[0]}. Run the Termux bootstrap first."
        ) from None
    if result.returncode:
        detail = (result.stderr or result.stdout or "").strip()
        # gh auth tokens are never requested or printed by this CLI.
        raise InstallerError(detail or f"Command failed: {command[0]}")
    return (result.stdout or "").strip()


def require_gh() -> None:
    if not shutil.which("gh"):
        raise InstallerError(
            "GitHub CLI (gh) is missing. In Termux, install dependencies first: "
            "apt update && apt install -y git python openssh curl gh"
        )


def ensure_workflow_scope() -> None:
    """Ensure Git-over-HTTPS can push files under .github/workflows."""
    status = _run(["gh", "auth", "status", "--hostname", "github.com"])
    scope_line = next(
        (line for line in status.splitlines() if "token scopes:" in line.lower()),
        "",
    )
    if not re.search(r"['\"]workflow['\"]", scope_line):
        print("GitHub needs the additional 'workflow' permission to install its Actions workflow.")
        _run(
            ["gh", "auth", "refresh", "--hostname", "github.com", "--scopes", "workflow"],
            capture=False,
        )
        status = _run(["gh", "auth", "status", "--hostname", "github.com"])
        scope_line = next(
            (line for line in status.splitlines() if "token scopes:" in line.lower()),
            "",
        )
        if not re.search(r"['\"]workflow['\"]", scope_line):
            raise InstallerError("GitHub did not grant the required workflow OAuth scope.")


def authenticated_user() -> dict:
    require_gh()
    raw = _run(["gh", "api", "user"])
    try:
        user = json.loads(raw)
    except json.JSONDecodeError:
        raise InstallerError("GitHub CLI returned invalid account information.") from None
    if not user.get("login") or not user.get("id"):
        raise InstallerError("Could not verify the authenticated GitHub account.")
    return user


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pushbridge-installer",
        description="Prepare Termux and provision a public personal PushBridge repository.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("auth", help="sign in to GitHub using the official GitHub CLI")
    sub.add_parser("whoami", help="show the GitHub account signed in through gh")
    create = sub.add_parser("create-repo", help="create a PUBLIC repository (public only)")
    create.add_argument("--name", required=True, help="new repository name")
    create.add_argument("--description", default="Personal Android PushBridge")
    provision = sub.add_parser("provision", help="upload the reviewed runtime to an existing PUBLIC repository")
    provision.add_argument("--repo", required=True, help="customer repository owner/name")
    provision.add_argument("--source-root", required=True, help="local installer checkout directory")

    args = parser.parse_args(argv)
    try:
        require_gh()
        if args.action == "auth":
            _run([
                "gh", "auth", "login", "--hostname", "github.com",
                "--git-protocol", "https", "--web", "--scopes", "workflow",
            ], capture=False)
            user = authenticated_user()
            print("GitHub authorization successful for @" + str(user["login"]))
            return 0

        user = authenticated_user()
        if args.action == "whoami":
            print("Authenticated GitHub account: @" + str(user["login"]))
            return 0

        if args.action == "provision":
            if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
                raise InstallerError("Repository must be owner/name.")
            metadata = json.loads(_run(["gh", "api", "repos/" + args.repo]))
            if metadata.get("private") is not False or metadata.get("visibility") != "public":
                raise InstallerError("Target repository is not confirmed PUBLIC; upload stopped.")
            ensure_workflow_scope()
            source_root = Path(args.source_root).resolve()
            if not (source_root / "runtime" / "bridge.py").is_file():
                raise InstallerError("Installer source checkout does not contain the reviewed runtime bundle.")
            provision_runtime(source_root, args.repo, user)
            print("Customer runtime uploaded to " + args.repo + " (branch push-bridge).")
            return 0

        if args.action == "create-repo":
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", args.name or ""):
                raise InstallerError("Repository name contains unsupported characters.")
            owner = str(user["login"])
            full_name = owner + "/" + args.name
            created = True
            try:
                _run([
                    "gh", "repo", "create", args.name, "--public",
                    "--description", args.description,
                ], capture=False)
            except InstallerError:
                # A previous installer attempt may have created the repo before
                # a later step failed. Reuse only this user's confirmed public repo.
                created = False
            raw = _run(["gh", "api", "repos/" + full_name])
            repo = json.loads(raw)
            if repo.get("owner", {}).get("login", "").lower() != owner.lower():
                raise InstallerError("Repository owner mismatch; provisioning stopped.")
            if repo.get("private") is not False or repo.get("visibility") != "public":
                raise InstallerError("GitHub did not confirm a public repository. Provisioning stopped.")
            print(("PUBLIC repository created: " if created else "Reusing existing PUBLIC repository: ") + full_name)
            print("URL: " + str(repo.get("html_url", "")))
            return 0

        parser.error("Unsupported action.")
    except (InstallerError, json.JSONDecodeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
