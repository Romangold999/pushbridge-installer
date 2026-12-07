"""Small, dependency-free GitHub REST client for customer provisioning."""
from __future__ import annotations

import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
USER_AGENT = "PushBridge-Installer"


class GitHubAPIError(RuntimeError):
    def __init__(self, status: int, message: str, accepted_permissions: str = ""):
        self.status = status
        self.accepted_permissions = accepted_permissions
        suffix = (
            " Required permissions: " + accepted_permissions
            if accepted_permissions
            else ""
        )
        super().__init__(f"GitHub API HTTP {status}: {message}.{suffix}")


class GitHubAPI:
    def __init__(
        self,
        token_provider: Callable[[], str],
        *,
        opener: Callable = urllib.request.urlopen,
        timeout: int = 25,
    ) -> None:
        self.token_provider = token_provider
        self.opener = opener
        self.timeout = timeout

    def request(self, method: str, path: str, body: dict | None = None) -> dict:
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("GitHub API path must be a relative API path.")
        token = self.token_provider()
        if not token:
            raise GitHubAPIError(401, "No GitHub access token is available")
        payload = None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if body is not None:
            payload = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            API_ROOT + path, data=payload, method=method.upper(), headers=headers
        )
        try:
            with self.opener(request, timeout=self.timeout) as response:
                raw = response.read(2 * 1024 * 1024)
        except urllib.error.HTTPError as exc:
            try:
                error = json.loads(exc.read(8192).decode("utf-8"))
                message = str(error.get("message") or "request rejected")
            except Exception:
                message = "request rejected"
            accepted = exc.headers.get("X-Accepted-GitHub-Permissions", "")
            raise GitHubAPIError(exc.code, message, accepted) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubAPIError(0, "network error: " + type(exc).__name__) from None
        if not raw:
            return {}
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise GitHubAPIError(502, "GitHub returned invalid JSON") from None
        if not isinstance(result, dict):
            raise GitHubAPIError(502, "GitHub returned an unexpected response")
        return result

    def authenticated_user(self) -> dict:
        user = self.request("GET", "/user")
        if not user.get("login") or not user.get("id"):
            raise GitHubAPIError(502, "Could not verify the authenticated GitHub account")
        return user

    def create_private_repository(self, name: str, description: str = "") -> dict:
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", name or ""):
            raise ValueError("Repository name contains unsupported characters.")
        created = self.request(
            "POST",
            "/user/repos",
            {
                "name": name,
                "description": description,
                "private": True,
                "auto_init": True,
                "has_issues": True,
                "has_wiki": False,
                "has_projects": False,
            },
        )
        if not created.get("full_name") or created.get("private") is not True:
            raise GitHubAPIError(502, "GitHub did not confirm a private repository")
        return created

    def create_branch(self, owner: str, repo: str, branch: str, base_branch: str) -> dict:
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", branch or ""):
            raise ValueError("Invalid branch name.")
        if branch == base_branch:
            raise ValueError("The new branch must differ from the base branch.")
        encoded_base = urllib.parse.quote(base_branch, safe="")
        base = self.request(
            "GET", f"/repos/{owner}/{repo}/git/ref/heads/{encoded_base}"
        )
        sha = base.get("object", {}).get("sha")
        if not sha:
            raise GitHubAPIError(502, "Could not resolve the base branch commit")
        return self.request(
            "POST",
            f"/repos/{owner}/{repo}/git/refs",
            {"ref": "refs/heads/" + branch, "sha": sha},
        )

    def put_text_file(
        self,
        owner: str,
        repo: str,
        path: str,
        content: str,
        *,
        branch: str,
        message: str,
        existing_sha: str | None = None,
    ) -> dict:
        if not path or path.startswith("/") or ".." in path.split("/"):
            raise ValueError("Invalid repository file path.")
        body = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "branch": branch,
        }
        if existing_sha:
            body["sha"] = existing_sha
        return self.request(
            "PUT",
            f"/repos/{owner}/{repo}/contents/{urllib.parse.quote(path, safe='/')}",
            body,
        )
