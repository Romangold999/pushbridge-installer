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

## Agent Loop (resumable task journal)\n\nThe installer adds an optional, separate Agent Loop sidecar. It records a goal, current step, result, analysis, next action, checkpoints and one of five states: `RUNNING`, `WAITING_CHATGPT`, `WAITING_APPROVAL`, `COMPLETED`, `NEED_RECOVERY`. The work cycle is **command → result → analysis → next command**. On a new chat, ChatGPT can resume by reading `pushbridge-agent show`.\n\nThe sidecar does not modify `bridge.py`, the command queue, GitHub Actions or the tunnel; it does not execute shell commands itself and cannot autonomously wake ChatGPT. It only stores a private local journal (directory mode `0700`, state file mode `0600`).\n\nCommands:\n\n- `pushbridge-agent init --goal 'Describe the goal'` — initialize a task.\n- `pushbridge-agent show` — display saved state for resumption.\n- `pushbridge-agent update --result '...' --analysis '...' --next-action '...' --status RUNNING --advance` — save a checkpoint and move to the next step.\n- `pushbridge-agent update --status WAITING_APPROVAL` — pause for approval.\n- `pushbridge-agent update --status WAITING_CHATGPT` — wait for the next ChatGPT session.\n- `pushbridge-agent update --status NEED_RECOVERY` — mark an interrupted or failed task.\n- `pushbridge-agent update --status COMPLETED` — mark completion.\n- `rollback-agent-loop` — remove only the Agent Loop sidecar and its local journal; it does not stop or alter PushBridge core, keys, config, repository or tunnel.\n\n## Lifecycle commands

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
