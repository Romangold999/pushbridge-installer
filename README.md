# PushBridge Installer

One-command provisioning for a personal PushBridge on Android Termux.

**Repository:** [Romangold999/pushbridge-installer](https://github.com/Romangold999/pushbridge-installer)  
**Status:** installer logic updated for fresh installs and in-place repairs; clean-device and upgrade end-to-end validation are still pending.

## Non-negotiable design decisions

- Every customer's PushBridge repository is **public**. Private repositories are not an option in the installer.
- Public repository content is visible to everyone. No tokens, passwords, private keys, tunnel credentials or personal data may ever be committed.
- The installer updates package indexes and installs required tools through `apt`; it does not run a full system upgrade on every rerun.
- Package installation uses `apt` directly, so a first-run install does not depend on a previously selected `pkg` mirror.
- The customer uses the official GitHub CLI (`gh`) and their own GitHub account. No product-owned GitHub App or Client ID is required.
- GitHub Actions uses OIDC to authenticate workflow-to-device dispatch. OIDC is separate from the user's GitHub CLI login.
- Every customer receives their own GitHub login, SSH key pair, device identity and local runtime state. tunnl.gg uses its free stable-URL mode, bound to each device SSH key. Each device performs a one-time email-link registration of its own public SSH key; the private key never leaves the phone. No maintainer/customer credentials or keys are copied or reused.
- Customer repositories are populated from a reviewed source-file allowlist, never by copying a developer working tree wholesale; secret scanning runs before upload.

## One-command entry point

Run inside Android Termux:

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Romangold999/pushbridge-installer/main/install.sh)
```

The installer updates package indexes (it does not run a full system upgrade on every rerun), installs dependencies, verifies GitHub HTTPS, and checks whether this Termux already has a PushBridge identity. Existing installations are repaired in place without creating another GitHub repository or replacing SSH keys. A fresh device is authorized through GitHub CLI Device Flow, receives one **public** customer repository, gets its own device identity, and starts a one-time tunnl.gg SSH-key registration flow. The customer opens the one-time sign-in link in a browser; after approval, the daemon connects using `stable@proxy.tunnl.gg`. The stable URL is published to the customer repository and remains the same across reconnects.

The installer does not run `pkg update` or `pkg upgrade` before repairing the package set. This is intentional: Termux's `pkg` wrapper uses curl for mirror checks and can fail precisely when curl/libcurl/OpenSSL are out of sync.

### Recovery when the initial download command itself cannot run

If curl is already broken, the first download cannot start. Run this short recovery command manually, then retry the installer:

```bash
apt update && apt install --reinstall -y curl libcurl openssl
```

If `apt update` reports an unavailable repository, run `termux-change-repo` and select an official Termux mirror. Do not delete Termux's `$PREFIX` or reinstall Termux as the first response. The installer cannot repair a broken downloader before it has been downloaded; this is the one unavoidable bootstrap exception.

## Customer flow

1. Verify Android/Termux and architecture.
2. Update package indexes and install required Termux tools with `apt`.
3. Verify curl and Git HTTPS; install `git`, `python`, `openssh`, `curl` and `gh` through apt.
4. Start GitHub CLI Device Flow login, if needed.
5. Verify the signed-in GitHub account.
6. Create and verify a **public** customer repository.
7. Upload only reviewed runtime files and the OIDC workflow.
8. Generate a fresh per-device Ed25519 key, config, device ID and local journal.
9. Create a per-device Ed25519 SSH key and local configuration.
10. Run the one-time free tunnl.gg key registration (`link@proxy.tunnl.gg`) and confirm the email sign-in link in the browser.
11. Start the daemon using `stable@proxy.tunnl.gg`; publish the key-bound stable URL to `push-bridge/tunnel-url.txt`.
12. On reconnect, reuse the same registered key and URL. No new GitHub repository or SSH identity is created.

## Automatic checks, repair and removal

- The installer detects an existing `~/.config/pushbridge/config.json` before creating a repository. It will not create a duplicate repository or replace an existing device identity.
- `pushbridge-maintenance check` checks config, SSH identity files, runtime files, launchers and whether the configured GitHub repository is public.
- Re-running the installer on an existing installation refreshes only local runtime source files and preserves config, SSH keys, repository and tunnel identity. If config or identity files are missing/corrupt, it stops rather than guessing or generating replacement keys.
- `pushbridge-maintenance uninstall` asks for the exact confirmation phrase, stops the matching daemon when it can verify its command line, and moves only PushBridge local files into a private recovery backup. It does not delete the GitHub repository or tunnl.gg account.
- The backup is under `~/.local/share/pushbridge-uninstall-backups/`. Review it before manually deleting it. A remote GitHub repository must be deleted separately by its owner.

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
- `rollback-agent-loop` — remove only the Agent Loop sidecar and its local journal; it does not stop or alter PushBridge core, keys, config, repository or tunnel.
- `pushbridge-maintenance check|repair|uninstall` — verify, repair local runtime files, or safely remove the local installation (with backup).

## Lifecycle commands

- `pushbridge register` — one-time free SSH-key registration through tunnl.gg email sign-in; required before first stable tunnel start.
- `pushbridge start` — start the local listener and reconnecting stable reverse tunnel (also started automatically by the installer).
- `pushbridge status` — show process state, repository and tunnel URL.
- `pushbridge logs` — show recent daemon logs.

The stable tunnl.gg URL is derived from the registered device SSH key and therefore does not change when the SSH session reconnects. Free tunnels still close after two hours idle or 24 hours maximum; PushBridge reconnects automatically and receives the same URL again. Browser visitors may see tunnl.gg’s anti-phishing warning page; webhook clients such as GitHub Actions do not.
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
