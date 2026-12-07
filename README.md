# PushBridge Installer

One-command provisioning for a personal PushBridge on Android Termux.

**Repository:** [Romangold999/pushbridge-installer](https://github.com/Romangold999/pushbridge-installer)  
**Status:** implementation complete; clean-device end-to-end validation and public release are pending.

## Non-negotiable design decisions

- Every customer's PushBridge repository is **public**. Private repositories are not an option in the installer.
- Public repository content is visible to everyone. No tokens, passwords, private keys, tunnel credentials or personal data may ever be committed.
- Termux dependencies are installed before any GitHub command is invoked.
- The customer uses the official GitHub CLI (`gh`) and their own GitHub account. No product-owned GitHub App or Client ID is required.
- GitHub Actions uses OIDC to authenticate workflow-to-device dispatch. OIDC is separate from the user's GitHub CLI login.
- Every customer receives their own GitHub login, SSH key pair, tunnel registration, device identity and local runtime state. No maintainer/customer credentials or keys are copied or reused.
- Customer repositories are populated from a reviewed source-file allowlist, never by copying a developer working tree wholesale; secret scanning runs before upload.

## One-command entry point

Run inside Android Termux:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Romangold999/pushbridge-installer/main/install.sh)
```

The installer prepares Termux, installs `gh`, signs the customer into GitHub using Device Flow, creates a **public** customer repository, provisions the runtime, creates a fresh device identity and installs the `pushbridge` lifecycle command.

The installer also requests GitHub's additional `workflow` OAuth scope so it can add the Actions workflow to the customer's repository. The customer must still complete tunnl.gg's interactive SSH-key registration. This provider confirmation cannot safely be automated away.

## Customer flow

1. Verify Android/Termux and architecture.
2. Install Termux packages (including GitHub CLI) using `pkg`.
3. Start GitHub CLI Device Flow login, if needed.
4. Verify the signed-in GitHub account.
5. Create and verify a **public** customer repository.
6. Upload only reviewed runtime files and the OIDC workflow.
7. Generate a fresh per-device Ed25519 key, config, device ID and local journal.
8. Run `pushbridge register` and finish tunnl.gg's browser/email confirmation.
9. Run `pushbridge start`; the daemon publishes the resulting tunnel URL into the customer's workflow configuration.

## Lifecycle commands

- `pushbridge register` — register the device's SSH public key with tunnl.gg.
- `pushbridge start` — start the local listener and reconnecting reverse tunnel.
- `pushbridge status` — show process state, repository and tunnel URL.
- `pushbridge logs` — show recent daemon logs.
- `pushbridge stop` — stop the daemon and release the optional Termux wake lock.

## Architecture and security

See:
- [Installer design](docs/INSTALLER_DESIGN.md)
- [Reference implementation audit](docs/REFERENCE_AUDIT.md)
- [Security model](SECURITY.md)
- [Test plan](docs/TEST_PLAN.md)
- [Development roadmap](ROADMAP.md)

The runtime preserves the event-driven model: GitHub Actions + GitHub OIDC + tunnl.gg reverse SSH tunnel + local Termux daemon. No polling loop is used.

**Important security limitations:** customer repositories, commands and command output are public. Shell commands execute with the Termux app user's privileges; there is no shell sandbox. Never send secrets or private data through commands/results. This implementation has passed repository CI and static/unit checks, but the separate-device end-to-end test and public release gate remain outstanding.
