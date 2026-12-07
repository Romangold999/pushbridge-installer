"""Command-line entry point for the GitHub provisioning prototype."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .github_api import GitHubAPI, GitHubAPIError
from .github_auth import (
    DeviceFlow,
    GitHubAuthError,
    TokenStore,
    get_valid_access_token,
)

CLIENT_ID_ENV = "PUSHBRIDGE_GITHUB_APP_CLIENT_ID"


def _client_id() -> str:
    value = os.environ.get(CLIENT_ID_ENV, "").strip()
    if not value:
        raise GitHubAuthError(
            "GitHub App Client ID is not configured yet. "
            "The maintainer must register the GitHub App and publish its public Client ID."
        )
    return value


def _store() -> TokenStore:
    return TokenStore(
        Path.home() / ".config" / "pushbridge-installer" / "github-auth.json"
    )


def _flow() -> DeviceFlow:
    return DeviceFlow(_client_id())


def _api() -> GitHubAPI:
    flow = _flow()
    store = _store()
    return GitHubAPI(lambda: get_valid_access_token(flow, store))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pushbridge-installer",
        description="GitHub authorization and private repository provisioning prototype.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("auth", help="authorize this device with GitHub App Device Flow")
    sub.add_parser("whoami", help="show the GitHub account authorized on this device")
    create = sub.add_parser("create-repo", help="create a private repository")
    create.add_argument("--name", required=True, help="new repository name")
    create.add_argument("--description", default="Personal Android PushBridge")
    args = parser.parse_args(argv)

    try:
        if args.action == "auth":
            flow = _flow()
            tokens = flow.authorize()
            _store().save(tokens)
            api = GitHubAPI(lambda: str(tokens["access_token"]))
            user = api.authenticated_user()
            print("GitHub authorization successful for @" + str(user["login"]))
            print("Credentials stored locally with restrictive file permissions.")
            return 0

        api = _api()
        if args.action == "whoami":
            user = api.authenticated_user()
            print("Authenticated GitHub account: @" + str(user["login"]))
            return 0

        if args.action == "create-repo":
            user = api.authenticated_user()
            repo = api.create_private_repository(args.name, args.description)
            print("Private repository created: " + str(repo["full_name"]))
            print("Account: @" + str(user["login"]))
            print("URL: " + str(repo.get("html_url", "")))
            return 0

        parser.error("Unsupported action.")
    except (GitHubAuthError, GitHubAPIError, ValueError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
