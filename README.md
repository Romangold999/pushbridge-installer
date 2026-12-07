# PushBridge Installer

One-command provisioning for a personal PushBridge on Android Termux.

**Repository:** [Romangold999/pushbridge-installer](https://github.com/Romangold999/pushbridge-installer)  
**Status:** early development — not ready for public installation yet.

## Goal

Help an Android user set up their own isolated PushBridge environment:
- prepare Termux and verify the device/runtime;
- authorize the user's own GitHub account through a dedicated GitHub App Device Flow;
- create a personal repository and upload the event-driven bridge files;
- register a separate SSH key with tunnl.gg and establish the reverse tunnel;
- configure GitHub Actions OIDC dispatch and verify an end-to-end command;
- provide safe status, logs, update and recovery commands.

The installer must never reuse the developer's GitHub token, private key, repository, tunnel identity or configuration.

## Planned one-command entry point

Once the installer is implemented and independently tested, the intended command is:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Romangold999/pushbridge-installer/main/install.sh)
```

**Do not run this command yet.** The script and customer onboarding flow are not complete.

## Architecture

See:
- [Installer design](docs/INSTALLER_DESIGN.md)
- [GitHub App setup checklist](docs/GITHUB_APP_SETUP.md)
- [Reference implementation audit](docs/REFERENCE_AUDIT.md)
- [Security model](SECURITY.md)
- [Test plan](docs/TEST_PLAN.md)
- [Development roadmap](ROADMAP.md)

## Code started

- `src/pushbridge_installer/github_auth.py` — GitHub App Device Flow, refresh-token handling and local token storage.
- `src/pushbridge_installer/github_api.py` — minimal GitHub REST client for account verification, private repository creation, branch creation and file uploads.
- `src/pushbridge_installer/cli.py` — prototype commands for Device Flow authorization, account verification and private repository creation.
- `tests/` — standard-library unit tests.
- `.github/workflows/tests.yml` — CI test workflow.

The target runtime preserves the event-driven model: GitHub Actions + GitHub OIDC + tunnl.gg reverse SSH tunnel + local Termux daemon. No polling loop is planned.

## Current development state

- [x] Dedicated public installer repository created.
- [x] Existing PushBridge architecture and implementation inspected.
- [x] Critical legacy dependency identified: the old setup script reads a token from the old bridge config.
- [x] New installer architecture and security requirements documented.
- [x] Initial GitHub Device Flow and REST API client modules added.
- [x] Unit tests and GitHub Actions CI workflow added.
- [ ] Register/configure the dedicated GitHub App and enable Device Flow.
- [ ] Implement a customer-safe GitHub authorization and repository provisioning flow.
- [ ] Refactor the daemon so repository/branch are per-installation configuration, not hardcoded developer values.
- [ ] Implement tunnl.gg registration and tunnel URL configuration.
- [ ] Add automated tests and independent-device validation.
- [ ] Publish a release only after security and end-to-end checks pass.

## Important

This project is not yet a supported installer release. It must not be marketed as ready, and no customer's phone should be used as a test environment until the installer has passed the test plan.
