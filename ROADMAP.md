# Roadmap

## Phase 0 — architecture and audit
- [x] Create a separate installer repository.
- [x] Audit the existing event-driven PushBridge source and operator protocol.
- [x] Record legacy token/config dependencies and hardcoded repository settings.
- [x] Define customer isolation and security requirements.

## Phase 1 — Termux bootstrap and GitHub provisioning
- [x] Decide that every customer repository is public-only (no private option).
- [x] Decide to use official GitHub CLI instead of a product-owned GitHub App.
- [x] Add an initial bootstrap that verifies Termux and installs required packages before invoking `gh`.
- [x] Implement GitHub CLI Device Flow login and account verification.
- [x] Implement public-only repository creation and verify visibility after creation.
- [ ] Test the bootstrap on a clean Termux install and disposable GitHub account.
- [x] Implement first-pass branch/file provisioning from an explicit allowlist to the customer's public repository.
- [ ] Test against a disposable GitHub account.

## Phase 2 — portable PushBridge runtime
- [x] Refactor repository/branch identity into per-install local config; daemon uses customer `gh` login instead of a stored PAT.
- [ ] Remove dependency on the old Termux bridge config and PAT.
- [ ] Strengthen command schema validation and replay protection.
- [ ] Pin workflow actions to immutable commit SHAs.
- [ ] Ensure public command/result files never contain secrets or personal data.
- [x] Implement explicit allowlist payload builder; never recursively copy maintainer runtime/home state.
- [x] Add secret-pattern scanning and reject symlink/runtime/credential paths before staging.
- [ ] Wire the validated payload builder into customer repository upload.
- [ ] Add secret scanning of the exact staged payload and fail closed on findings.
- [ ] Generate fresh per-customer SSH keys, device identity, tunnel registration, config and journal.
- [ ] Verify a second clean customer install cannot access or inherit the first customer's state.

## Phase 3 — tunnel onboarding
- [ ] Implement SSH key generation and restrictive permissions.
- [ ] Verify tunnl.gg host fingerprint from a trusted source.
- [ ] Implement separate provider registration and user confirmation.
- [ ] Persist tunnel URL locally and safely update the customer's workflow.

## Phase 4 — lifecycle commands
- [ ] Add idempotent install/update/status/start/stop/logs commands.
- [ ] Handle Android background restrictions and optional companion apps.
- [ ] Provide recovery and uninstall paths.

## Phase 5 — validation and release
- [ ] Complete the full test plan on a separate device/account.
- [ ] Audit repository history and release artifacts for secrets.
- [ ] Document public-repository privacy implications and limitations.
- [ ] Tag a tested release and publish the install command.
