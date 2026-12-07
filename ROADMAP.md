# Roadmap

## Phase 0 — architecture and audit
- [x] Create a separate installer repository.
- [x] Read the existing event-driven PushBridge source and operator protocol.
- [x] Identify legacy token/config dependencies and hardcoded repository settings.
- [x] Document the target customer provisioning flow and security boundary.

## Phase 1 — GitHub authorization and repository provisioning
- [x] Implement the initial GitHub App Device Flow client, token refresh handling and local token-store prototype.
- [x] Implement a minimal GitHub REST client for account verification, private repository creation, branch creation and file uploads.
- [x] Add an initial CLI prototype and automated unit tests.
- [ ] Register/configure a dedicated GitHub App and enable Device Flow.
- [ ] Validate the Device Flow and exact permissions with a disposable account.
- [ ] Complete idempotent customer repository provisioning and upload the bridge template.

## Phase 2 — portable PushBridge runtime
- [ ] Refactor repository, branch and endpoint settings into validated per-install config.
- [ ] Remove dependency on the old Termux bridge config and PAT.
- [ ] Remove unused or misleading HMAC configuration unless a defined HMAC protocol is actually implemented.
- [ ] Strengthen command schema validation and replay protection.
- [ ] Pin dependencies and workflow actions.

## Phase 3 — tunnel onboarding
- [ ] Implement SSH key generation and permissions.
- [ ] Verify the current tunnl.gg host fingerprint from a trusted source.
- [ ] Implement separate provider registration and user confirmation.
- [ ] Persist tunnel URL and safely update the repository workflow.

## Phase 4 — Termux installer and CLI
- [ ] Implement short one-command bootstrap.
- [ ] Install/check only required Termux packages.
- [ ] Add idempotent install/update/status/start/stop/logs commands.
- [ ] Handle Android background restrictions and optional companion apps.

## Phase 5 — validation and release
- [ ] Complete the full test plan on a separate device/account.
- [ ] Audit repository history and release artifacts for secrets.
- [ ] Document uninstall, recovery, privacy and limitations.
- [ ] Tag a tested release and publish the install command.
