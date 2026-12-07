"""GitHub App Device Flow for the PushBridge Termux installer.

Only the public GitHub App Client ID belongs in the installer. Tokens are stored
outside the checkout with restrictive permissions and are never printed.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Mapping

DEVICE_CODE_URL = "https://github.com/login/device/code"
ACCESS_TOKEN_URL = "https://github.com/login/oauth/access_token"
DEFAULT_TIMEOUT = 20


class GitHubAuthError(RuntimeError):
    """Raised when GitHub authorization or token refresh fails."""


def _post_form(
    url: str,
    fields: Mapping[str, str],
    *,
    timeout: int = DEFAULT_TIMEOUT,
    opener: Callable = urllib.request.urlopen,
) -> dict:
    body = urllib.parse.urlencode(fields).encode("ascii")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "PushBridge-Installer",
        },
    )
    try:
        with opener(request, timeout=timeout) as response:
            payload = response.read(64 * 1024)
    except urllib.error.HTTPError as exc:
        # Never include request headers or form fields in errors.
        try:
            payload = exc.read(4096)
            data = json.loads(payload.decode("utf-8"))
            message = data.get("error_description") or data.get("error") or "HTTP error"
        except Exception:
            message = "HTTP " + str(exc.code)
        raise GitHubAuthError("GitHub authorization request failed: " + str(message)) from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GitHubAuthError(
            "Cannot reach GitHub authorization service: " + type(exc).__name__
        ) from None

    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise GitHubAuthError("GitHub returned an unreadable authorization response.") from None
    if not isinstance(data, dict):
        raise GitHubAuthError("GitHub returned an invalid authorization response.")
    return data


class DeviceFlow:
    """Implements GitHub App OAuth 2.0 Device Authorization Grant."""

    def __init__(
        self,
        client_id: str,
        *,
        emit: Callable[[str], None] = print,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        wall_time: Callable[[], float] = time.time,
        opener: Callable = urllib.request.urlopen,
    ) -> None:
        if not client_id or client_id.strip() != client_id:
            raise ValueError("A valid GitHub App Client ID is required.")
        self.client_id = client_id
        self.emit = emit
        self.sleep = sleep
        self.monotonic = monotonic
        self.wall_time = wall_time
        self.opener = opener

    def authorize(self) -> dict:
        device = _post_form(
            DEVICE_CODE_URL,
            {"client_id": self.client_id, "scope": "offline_access"},
            opener=self.opener,
        )
        required = ("device_code", "user_code", "verification_uri", "expires_in")
        if any(not device.get(key) for key in required):
            raise GitHubAuthError("GitHub did not return all required device-flow fields.")

        interval = max(1, int(device.get("interval", 5)))
        expires_in = max(1, int(device["expires_in"]))
        deadline = self.monotonic() + expires_in

        self.emit("Open " + str(device["verification_uri"]))
        self.emit("Enter this one-time code: " + str(device["user_code"]))
        self.emit("The code expires in about " + str(expires_in) + " seconds.")
        self.emit("Waiting for GitHub approval…")

        while True:
            remaining = deadline - self.monotonic()
            if remaining <= 0:
                raise GitHubAuthError("The device code expired. Start authorization again.")
            self.sleep(min(interval, remaining))
            if self.monotonic() >= deadline:
                raise GitHubAuthError("The device code expired. Start authorization again.")

            result = _post_form(
                ACCESS_TOKEN_URL,
                {
                    "client_id": self.client_id,
                    "device_code": str(device["device_code"]),
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                },
                opener=self.opener,
            )
            if result.get("access_token"):
                return self._normalize_tokens(result)

            error = result.get("error")
            if error == "authorization_pending":
                continue
            if error == "slow_down":
                interval += 5
                continue
            if error == "expired_token":
                raise GitHubAuthError("The device code expired. Start authorization again.")
            if error == "access_denied":
                raise GitHubAuthError("GitHub authorization was denied by the user.")
            if error == "device_flow_disabled":
                raise GitHubAuthError("Device Flow is not enabled for the GitHub App.")
            if error:
                raise GitHubAuthError("GitHub Device Flow failed: " + str(error))
            raise GitHubAuthError("GitHub returned an unexpected Device Flow response.")

    def refresh(self, refresh_token: str) -> dict:
        if not refresh_token:
            raise GitHubAuthError("No refresh token is available; authorize again.")
        result = _post_form(
            ACCESS_TOKEN_URL,
            {
                "client_id": self.client_id,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            opener=self.opener,
        )
        if result.get("error"):
            raise GitHubAuthError(
                "GitHub token refresh failed: " + str(result.get("error"))
            )
        if not result.get("access_token"):
            raise GitHubAuthError("GitHub did not return a refreshed access token.")
        normalized = self._normalize_tokens(result)
        if not normalized.get("refresh_token"):
            normalized["refresh_token"] = refresh_token
        return normalized

    def _normalize_tokens(self, result: Mapping[str, object]) -> dict:
        access_token = result.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise GitHubAuthError("GitHub returned an invalid access token.")
        now = int(self.wall_time())
        expires_in = result.get("expires_in")
        refresh_expires_in = result.get("refresh_token_expires_in")
        return {
            "token_type": str(result.get("token_type") or "bearer"),
            "access_token": access_token,
            "refresh_token": result.get("refresh_token"),
            "expires_at": now + int(expires_in) if expires_in else None,
            "refresh_token_expires_at": (
                now + int(refresh_expires_in) if refresh_expires_in else None
            ),
        }


class TokenStore:
    """Atomic local token storage; this is not encryption or cloud secret storage."""

    def __init__(self, path: str | os.PathLike | None = None) -> None:
        self.path = Path(path or Path.home() / ".config/pushbridge-installer/github-auth.json")

    def save(self, tokens: Mapping[str, object]) -> None:
        parent = self.path.parent
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(parent, 0o700)
        fd, temporary = tempfile.mkstemp(prefix=".github-auth-", dir=str(parent))
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(dict(tokens), handle, separators=(",", ":"))
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
            os.chmod(self.path, 0o600)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def load(self) -> dict | None:
        try:
            if self.path.is_symlink():
                raise GitHubAuthError("Refusing to read a symlink as the token store.")
            with self.path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except FileNotFoundError:
            return None
        except (OSError, json.JSONDecodeError):
            raise GitHubAuthError("The local GitHub token store is unreadable.") from None
        if not isinstance(data, dict) or not data.get("access_token"):
            raise GitHubAuthError("The local GitHub token store has an invalid format.")
        return data

    def delete(self) -> None:
        try:
            if self.path.is_symlink():
                raise GitHubAuthError("Refusing to delete a symlink as the token store.")
            self.path.unlink()
        except FileNotFoundError:
            pass


def get_valid_access_token(
    flow: DeviceFlow,
    store: TokenStore,
    *,
    refresh_margin: int = 120,
    now: Callable[[], float] = time.time,
) -> str:
    """Return a currently valid access token, refreshing it when possible."""
    tokens = store.load()
    if tokens:
        expires_at = tokens.get("expires_at")
        if expires_at is None or int(expires_at) > int(now()) + refresh_margin:
            return str(tokens["access_token"])
        refresh_token = tokens.get("refresh_token")
        if refresh_token:
            updated = flow.refresh(str(refresh_token))
            store.save(updated)
            return str(updated["access_token"])
    updated = flow.authorize()
    store.save(updated)
    return str(updated["access_token"])
