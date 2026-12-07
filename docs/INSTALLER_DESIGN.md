# Installer design and provisioning flow

**Status:** revised 7 December 2026. Design decisions are binding; unchecked implementation steps are not complete.

## 1. Product boundary

Each customer gets a cryptographically and operationally independent PushBridge instance. Never reuse the maintainer's or another customer's GitHub session, repository, OAuth credentials, SSH key pair, tunnel URL, local config, command journal, replay cache, device identity or provider registration.

The existing event-driven implementation in `Romangold999/termux-bridge`, branch `push-bridge`, is a read-only protocol reference.

## 2. Mandatory decisions

1. **Customer repository visibility is PUBLIC, always.** The installer must not offer a private option and must verify GitHub reports `private=false` / `visibility=public`.
2. **No dedicated GitHub App.** Customer authentication and repository provisioning use the official GitHub CLI (`gh`) installed on the customer's Termux device.
3. **Dependencies first.** The bootstrap must verify Termux and install `git`, `python`, `openssh`, `curl` and `gh` with Termux's `pkg` before invoking any `gh` command.
4. **OIDC remains.** GitHub Actions OIDC is used later to authenticate workflow-to-device dispatch. It is not the same thing as GitHub CLI login.

## 3. Customer installation sequence

1. Customer opens Termux and runs the published one-line bootstrap.
2. Bootstrap verifies `$PREFIX`, `pkg`, Android and ABI; it stops with an explanation if this is not Termux.
3. Bootstrap updates package metadata and installs only the required packages that are missing. It must not invoke `gh` before checking/installing it.
4. Bootstrap downloads the installer source from this public repository and invokes its CLI.
5. CLI runs `gh auth login --hostname github.com --git-protocol https --web --scopes workflow` when a new login is needed. If an existing login lacks the `workflow` OAuth scope, the CLI runs `gh auth refresh --scopes workflow`. GitHub CLI displays a one-time code and device-login URL; the customer approves access in their browser.
6. CLI verifies the active account with `gh api user`. It must not print or export the OAuth token.
7. CLI creates the customer's repository with `gh repo create NAME --public` (never `--private`), then reads repository metadata and verifies public visibility.
8. Installer creates the dedicated branch and uploads the reviewed runtime/workflow files.
9. Installer generates a unique Ed25519 SSH key pair locally and verifies the pinned tunnl.gg host fingerprint. The private key remains on the customer's device.
10. Installer automatically starts the daemon. It connects to `proxy.tunnl.gg` first registers the device SSH public key once through `link@proxy.tunnl.gg` and the customer confirms the free email sign-in link. The daemon then connects as `stable@proxy.tunnl.gg`, deriving the same HTTPS URL from that registered key on every reconnect.
11. Daemon publishes the validated stable URL into `push-bridge/tunnel-url.txt` when first established or when the key-derived URL changes. Reconnects with the same registered key return the same URL. The workflow requests OIDC and is limited to changes to `push-bridge/command.json`.
12. A harmless end-to-end test is run; success is reported only after the matching result ID, sequence and exit code are verified.

## 4. Why public repositories

Public GitHub repositories are required by the product's cost model. GitHub Actions usage for standard GitHub-hosted runners in public repositories is free, subject to GitHub's applicable product limits and policies. This is not a blanket guarantee that every GitHub service or third-party tunnel is free.

Public means anyone can read repository contents, commits, workflow files, command files and result files. Therefore:
- never commit tokens, passwords, OAuth credentials, SSH private keys, tunnel credentials or personal data;
- never treat command/result JSON as secret or encrypted;
- validate every incoming command independently;
- use repository/ref-bound OIDC claims and replay protection;
- document that anyone can inspect public source and public operational metadata.

The installer must hard-fail if GitHub reports a private repository. Do not silently continue with a private repo.

## 5. GitHub CLI versus GitHub App

The GitHub CLI is installed on-device; it is not assumed to exist in a fresh Termux environment. The bootstrap installs it first using `pkg`. The user then authenticates their own GitHub account through the CLI's Device Flow.

A product-owned GitHub App is not required for this model. GitHub CLI authorization may grant broader user-account scopes than a narrowly permissioned GitHub App; explain the requested scopes and do not claim the CLI is inherently more restrictive.

The installer must never read credentials from the maintainer's device or copy a developer's `gh` session to customers. Each customer authenticates their own GitHub account locally on their own device.

## 6. OIDC runtime authentication

GitHub Actions requests a short-lived OIDC identity token with audience `termux-push-bridge` (`id-token: write`). The phone validates issuer, audience, RS256 signature, repository, branch/ref, subject, event, time claims and a persistent JTI replay journal before processing the event. Command IDs and sequences are also persisted; a corrupt replay journal causes execution to fail closed.

OIDC is separate from the GitHub CLI login:
- CLI login authorizes the user to create and populate their repository.
- OIDC authenticates a GitHub Actions workflow when it sends a runtime event to the phone.

## 7. Termux dependency bootstrap

Required baseline packages:
- `git`
- `python`
- `openssh`
- `curl`
- `gh` (GitHub CLI)

The bootstrap must:
- verify it is running in Termux (for example, `$PREFIX` points inside `/data/data/com.termux/files/usr` and `pkg` exists);
- run `pkg update` and install missing packages;
- verify each executable after installation;
- stop on package-manager failure and show the failed package;
- be safe to rerun;
- never change or stop an existing PushBridge process/tunnel during installer development or upgrade without explicit user confirmation.

Android companion apps such as Termux:API or Termux:Boot cannot be silently installed by a shell script. Detect and explain them only if selected features require them.

## 8. Runtime protocol to preserve

1. Controller writes one `ready` command to the configured repository.
2. GitHub Actions runs on a push to the configured branch.
3. Workflow requests an OIDC token.
4. Workflow sends the event to the customer's HTTPS tunnl.gg endpoint.
5. Termux daemon validates the OIDC token and replay controls.
6. Daemon fetches command data from the exact pushed commit SHA and validates ID, sequence, command and timeout.
7. Daemon executes the command in Termux and publishes the result.
8. Controller verifies matching ID, sequence, status and exit code.

HTTP 202 means accepted, not completed. No polling daemon is planned.

## 9. Per-customer isolation and secret lifecycle

For every fresh installation, generate or obtain independently:
- the customer's own GitHub CLI login (never copy the maintainer's `~/.config/gh` data);
- a fresh Ed25519 SSH key pair, with the private key stored only on that customer's device;
- a fresh per-device tunnl.gg SSH key registration and key-derived stable HTTPS endpoint;
- a new device identity, local config, command journal and replay-protection state;
- any local signing/encryption material required by the final runtime.

The public repository receives only reviewed source, non-secret workflow templates and non-sensitive operational data. No customer-specific credential or private key is written to Git history, command/result JSON or workflow logs. Any GitHub Actions secret used by the workflow must be created in that customer's own repository and must be narrowly scoped; prefer OIDC for runtime identity instead of long-lived PATs.

Provisioning must use an explicit allowlist of distributable source files, not a recursive copy of the maintainer's working tree or home directory. Exclude `.git`, `.env*`, `*.pem`, `*.key`, `id_*`, credential stores, local configs, logs, journals, caches, test fixtures containing secrets and runtime state. Scan the staged payload before the first commit and fail closed on suspicious credential-like content.

A clean install must start with an empty customer state directory. A reinstall must preserve that customer's own credentials only when the customer explicitly chooses an in-place repair/update; it must never import maintainer state.

## 10. Current blockers

- The runtime daemon still needs per-customer repository/branch configuration and removal of legacy developer-specific token/config dependencies.
- A fail-closed `payload.py` module now stages only caller-allowlisted UTF-8 files, rejects credential/runtime paths and symlinks, and scans likely secret patterns. It is wired into customer repository upload.
- Per-customer SSH key generation and pinned host-key verification are implemented in the local initializer; live tunnl.gg registration and full connection verification are not yet tested.
- OIDC validation, durable replay protection and end-to-end testing on a separate account/device remain required.
