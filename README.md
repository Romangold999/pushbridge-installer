# PushBridge Installer

One-command provisioning for a personal PushBridge on Android Termux.

**Repository:** [Romangold999/pushbridge-installer](https://github.com/Romangold999/pushbridge-installer)  
**Status:** early development — not ready for public installation yet.

## Non-negotiable design decisions

- Every customer's PushBridge repository is **public**. Private repositories are not an option in the installer.
- Public repository content is visible to everyone. No tokens, passwords, private keys, tunnel credentials or personal data may ever be committed.
- Termux dependencies are installed before any GitHub command is invoked.
- The customer uses the official GitHub CLI (`gh`) and their own GitHub account. No product-owned GitHub App or Client ID is required.
- GitHub Actions uses OIDC to authenticate workflow-to-device dispatch. OIDC is separate from the user's GitHub CLI login.
- Every customer receives their own GitHub login, SSH key pair, tunnel registration, device identity and local runtime state. No maintainer/customer credentials or keys are copied or reused.
- Customer repositories are populated from a reviewed source-file allowlist, never by copying a developer working tree wholesale; secret scanning runs before upload.

## Planned one-command entry point

Once the full installer is implemented and independently tested:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Romangold999/pushbridge-installer/main/install.sh)
```

**Do not run this command yet.** The current bootstrap is an in-development provisioning stage, not a complete PushBridge installation.

## Customer flow

1. Verify Android/Termux and architecture.
2. Install missing Termux packages (including GitHub CLI) using `pkg`.
3. Start GitHub CLI Device Flow login.
4. Verify the signed-in GitHub account.
5. Create a **public** customer repository.
6. Upload the reviewed event-driven bridge source and workflow.
7. Register a separate per-device SSH key with tunnl.gg.
8. Configure OIDC dispatch and verify an end-to-end command.

## Architecture

See:
- [Installer design](docs/INSTALLER_DESIGN.md)
- [Reference implementation audit](docs/REFERENCE_AUDIT.md)
- [Security model](SECURITY.md)
- [Test plan](docs/TEST_PLAN.md)
- [Development roadmap](ROADMAP.md)

The target runtime preserves the event-driven model: GitHub Actions + GitHub OIDC + tunnl.gg reverse SSH tunnel + local Termux daemon. No polling loop is planned.

## Current development state

The first provisioning slice now installs Termux packages (including `gh`), signs in through GitHub CLI, and creates/verifies a public repository. It now uploads a portable daemon and OIDC workflow template, creates a fresh local device identity and SSH key, and keeps the private key on the customer's device. Tunnel registration and end-to-end verification remain untested.

- [x] Separate public installer repository created.
- [x] Existing event-driven PushBridge architecture audited.
- [x] Architecture decision changed to GitHub CLI; no dedicated GitHub App.
- [x] Customer repository visibility fixed as public-only in the design.
- [x] Termux dependency bootstrap designed to install `gh` before using it.
- [x] Replace customer authorization/provisioning with the GitHub CLI implementation.
- [x] Add the initial Termux bootstrap script and CLI provisioning tests.
- [x] Add a portable customer daemon that reads repository/branch from local config and uses the customer's own `gh` login (CI syntax/static tests added).
- [x] Add public-only customer runtime provisioning from an explicit secret-scanned allowlist (CI coverage added).
- [ ] Complete tunnel registration/start lifecycle and verify OIDC end-to-end on a disposable device.
- [ ] Validate on a disposable GitHub account and separate Android device.

## Important

This project is not yet a supported installer release. Do not market it as ready or ask customers to run it until the complete clean-install test passes.
