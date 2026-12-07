"""GitHub CLI based customer provisioning commands."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys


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
            "pkg update && pkg install git python openssh curl gh"
        )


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

    args = parser.parse_args(argv)
    try:
        require_gh()
        if args.action == "auth":
            _run([
                "gh", "auth", "login", "--hostname", "github.com",
                "--git-protocol", "https", "--web",
            ], capture=False)
            user = authenticated_user()
            print("GitHub authorization successful for @" + str(user["login"]))
            return 0

        user = authenticated_user()
        if args.action == "whoami":
            print("Authenticated GitHub account: @" + str(user["login"]))
            return 0

        if args.action == "create-repo":
            if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", args.name or ""):
                raise InstallerError("Repository name contains unsupported characters.")
            _run([
                "gh", "repo", "create", args.name, "--public",
                "--description", args.description, "--confirm",
            ], capture=False)
            owner = str(user["login"])
            full_name = owner + "/" + args.name
            raw = _run(["gh", "api", "repos/" + full_name])
            repo = json.loads(raw)
            if repo.get("private") is not False or repo.get("visibility") != "public":
                raise InstallerError(
                    "GitHub did not confirm a public repository. Provisioning stopped."
                )
            print("PUBLIC repository created: " + full_name)
            print("URL: " + str(repo.get("html_url", "")))
            return 0

        parser.error("Unsupported action.")
    except (InstallerError, json.JSONDecodeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
