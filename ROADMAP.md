# Roadmap

## Phase 0 — architecture and audit
- [x] Create a separate installer repository.
- [x] Audit the existing event-driven PushBridge source and operator protocol.
- [x] Record legacy token/config dependencies and hardcoded repository settings.
- [x] Define customer isolation and security requirements.

## Phase 1 — Termux bootstrap and GitHub provisioning
- [x] Public-only customer repository creation and metadata verification.
- [x] Official GitHub CLI Device Flow authorization; no dedicated GitHub App.
- [x] Termux dependency bootstrap installs `gh` before using it.
- [x] Provision customer runtime from a strict allowlist with secret scanning.
- [x] CI coverage for CLI, payload isolation, portability and shell syntax.

## Phase 2 — portable PushBridge runtime
- [x] Customer-specific repository and branch config; no maintainer repository constants.
- [x] Customer's own `gh` login; no legacy PAT/config lookup.
- [x] OIDC issuer, audience, signature, repository, ref, subject, event and time validation.
- [x] Persistent OIDC token replay journal and persistent command ID/sequence journal.
- [x] Exact pushed commit SHA used to retrieve the command.
- [x] Per-customer Ed25519 key, device identity, local config and runtime directory.
- [x] Pinned tunnl.gg host key fingerprint checked using a temporary key file.
- [x] Launcher installed into Termux PATH with start/stop/status/logs commands.

## Phase 3 — automatic anonymous tunnel
- [x] Use tunnl.gg's no-account random URL mode; no manual provider registration.
- [x] Reconnecting tunnel and health endpoint.
- [x] Daemon stores the current tunnel URL locally and updates the customer repository on every new session.
- [x] One-command installer starts the daemon and waits for successful URL publication.
- [ ] Verify anonymous tunnel and URL rotation behavior on a disposable device.

## Phase 4 — lifecycle and recovery
- [x] Start, stop, status and logs commands.
- [x] Daemon handles termination and closes its tunnel child.
- [x] Interrupted commands are recorded and are not automatically rerun after restart.
- [ ] Validate Android background/battery behavior and recovery on a disposable device.

## Phase 5 — validation and release
- [x] Document public-repository privacy implications and runtime limitations.
- [x] Add repository CI and static/unit test coverage.
- [ ] Complete clean-install end-to-end test on a separate Android device and disposable GitHub account.
- [ ] Audit repository history and release artifacts for secrets.
- [ ] Tag a tested release and announce the install command.

Implementation work is complete for the current code milestone. Device validation is deliberately deferred; do not describe the installer as production-validated until those release gates pass.
