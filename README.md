# PushBridge Installer

One-command provisioning for a personal PushBridge on Android Termux.

**Repository:** [Romangold999/pushbridge-installer](https://github.com/Romangold999/pushbridge-installer)  
**Status:** implementation complete; clean-device end-to-end validation and public release are pending.

## Non-negotiable design decisions

- Every customer's PushBridge repository is **public**. Private repositories are not an option in the installer.
- Public repository content is visible to everyone. No tokens, passwords, private keys, tunnel credentials or personal data may ever be committed.
- Termux base packages are repaired/upgraded with `apt update && apt full-upgrade` **before** any use of Git, GitHub CLI or the `pkg` wrapper. This avoids the known Termux failure where `pkg` cannot start because its curl-based mirror check encounters mismatched curl/libcurl/OpenSSL libraries.
- Package installation uses `apt` directly, so a first-run install does not depend on a previously selected `pkg` mirror.
- The customer uses the official GitHub CLI (`gh`) and their own GitHub account. No product-owned GitHub App or Client ID is required.
- GitHub Actions uses OIDC to authenticate workflow-to-device dispatch. OIDC is separate from the user's GitHub CLI login.
- Every customer receives their own GitHub login, SSH key pair, tunnel registration, device identity and local runtime state. No maintainer/customer credentials or keys are copied or reused.
- Customer repositories are populated from a reviewed source-file allowlist, never by copying a developer working tree wholesale; secret scanning runs before upload.

## One-command entry point

Run inside Android Termux:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Romangold999/pushbridge-installer/main/install.sh)
```

The installer updates package indexes (it does not run a full system upgrade on every rerun), installs dependencies, verifies GitHub HTTPS, and checks whether this Termux already has a PushBridge identity. Existing installations are repaired in place without creating another GitHub repository or replacing SSH keys. A fresh device is authorized through GitHub CLI Device Flow, receives one **public** customer repository, and gets its own device identity.

The installer does not run `pkg update` or `pkg upgrade` before repairing the package set. This is intentional: Termux's `pkg` wrapper uses curl for mirror checks and can fail precisely when curl/libcurl/OpenSSL are out of sync.

### Recovery when the initial download command itself cannot run

If the existing Termux installation already has a broken curl executable, the one-line download cannot fetch the installer. First run this built-in package-manager recovery command manually:

```bash
apt update && apt full-upgrade -y
```

Then retry the one-command entry point. This is the documented Termux recovery path for broken curl caused by a partial package upgrade. If `apt update` reports an unavailable or invalid repository, run `termux-change-repo`, choose an official Termux mirror, then repeat the apt command. Do not delete Termux's `$PREFIX` or reinstall the app as the first response.

## Customer flow

1. Verify Android/Termux and architecture.
2. Refresh the complete Termux package set with `apt update && apt full-upgrade -y`.
3. Verify curl and Git HTTPS; install `git`, `python`, `openssh`, `curl` and `gh` through apt.
4. Start GitHub CLI Device Flow login, if needed.
5. Verify the signed-in GitHub account.
6. Create and verify a **public** customer repository.
7. Upload only reviewed runtime files and the OIDC workflow.
8. Generate a fresh per-device Ed25519 key, config, device ID and local journal.
9. Run `pushbridge register` and finish tunnl.gg's browser/email confirmation.
10. Run `pushbridge start`; the daemon publishes the resulting tunnel URL into the customer's workflow configuration.\n\n## Automatic checks, repair and removal\n\n- The installer detects an existing `~/.config/pushbridge/config.json` before creating a repository. It will not create a duplicate repository or replace an existing device identity.\n- `pushbridge-maintenance check` checks config, SSH identity files, runtime files, launchers and whether the configured GitHub repository is public.\n- Re-running the installer on an existing installation refreshes only local runtime source files and preserves config, SSH keys, repository and tunnel identity. If config or identity files are missing/corrupt, it stops rather than guessing or generating replacement keys.\n- `pushbridge-maintenance uninstall` asks for the exact confirmation phrase, stops the matching daemon when it can verify its command line, and moves only PushBridge local files into a private recovery backup. It does not delete the GitHub repository or tunnl.gg account.\n- The backup is under `~/.local/share/pushbridge-uninstall-backups/`. Review it before manually deleting it. A remote GitHub repository must be deleted separately by its owner.

## Agent Loop (resumable task journal)

The installer adds an optional, separate Agent Loop sidecar. It records a goal, current step, result, analysis, next action, checkpoints and one of five states: `RUNNING`, `WAITING_CHATGPT`, `WAITING_APPROVAL`, `COMPLETED`, `NEED_RECOVERY`. The work cycle is **command → result → analysis → next command**. On a new chat, ChatGPT can resume by reading `pushbridge-agent show`.

The sidecar does not modify `bridge.py`, the command queue, GitHub Actions or the tunnel; it does not execute shell commands itself and cannot autonomously wake ChatGPT. It only stores a private local journal (directory mode `0700`, state file mode `0600`).

Commands:

- `pushbridge-agent init --goal 'Describe the goal'` — initialize a task.
- `pushbridge-agent show` — display saved state for resumption.
- `pushbridge-agent update --result '...' --analysis '...' --next-action '...' --status RUNNING --advance` — save a checkpoint and move to the next step.
- `pushbridge-agent update --status WAITING_APPROVAL` — pause for approval.
- `pushbridge-agent update --status WAITING_CHATGPT` — wait for the next ChatGPT session.
- `pushbridge-agent update --status NEED_RECOVERY` — mark an interrupted or failed task.
- `pushbridge-agent update --status COMPLETED` — mark completion.
- `rollback-agent-loop` — remove only the Agent Loop sidecar and its local journal; it does not stop or alter PushBridge core, keys, config, repository or tunnel.\n- `pushbridge-maintenance check|repair|uninstall` — verify, repair local runtime files, or safely remove the local installation (with backup).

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
