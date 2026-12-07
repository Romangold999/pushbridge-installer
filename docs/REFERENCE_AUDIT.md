# Audit of the existing PushBridge implementation

**Scope:** read-only inspection of `Romangold999/termux-bridge`, branch `push-bridge`, on 7 December 2026. No source files in that repository were modified during this audit. Findings below are based on the inspected `push-bridge/setup.py`, `push-bridge/bridge.py`, `.github/workflows/push-bridge.yml`, and tracked `push-bridge/tunnel-url.txt`.

This is a focused engineering audit, not a formal penetration test.

## Findings that block reuse as a customer installer

### 1. Setup depends on the developer's legacy token file

The current setup script reads `~/.config/termux-bridge/config.json`, recursively searches it for a GitHub PAT, and requires exactly one token. The daemon repeats this dependency at startup. A clean customer Termux installation will not have this legacy config. The installer must replace this with customer-owned GitHub App Device Flow credentials.

### 2. Runtime repository and branch are hardcoded

The daemon constants point to `Romangold999/termux-bridge` and branch `push-bridge`. The customer runtime must load a validated repository owner/name and branch from its own local config. No customer's command may be written to the developer's repository.

### 3. Tunnel URL update paths are inconsistent

The workflow reads `push-bridge/tunnel-url.txt`. The daemon's `set_workflow_url()` instead searches the workflow YAML for `https://PENDING-TUNNEL-URL` and edits the YAML. These are different configuration channels. A clean customer installer needs one authoritative source and an idempotent update operation that changes the file actually consumed by the workflow.

### 4. HMAC secret is generated but not used by the inspected dispatch path

The setup script generates `hmac_secret`, writes it to local config, and prints it to the terminal as a value to add to GitHub Actions. The inspected workflow obtains a GitHub OIDC token, and the daemon verifies OIDC; no HMAC verification is present in the inspected webhook path. The new implementation must not generate, print or advertise a security secret unless a real, documented protocol consumes it.

### 5. OIDC replay cache is process-memory only

The inspected daemon stores seen JWT `jti` values in an in-memory dictionary. That cache is cleared on daemon restart. The command journal protects command IDs and sequence numbers, but token replay protection should also be reviewed for restart behavior and concurrent requests.

### 6. Command schema validation is incomplete

The daemon checks version, status, ID, sequence, command length, approval value and timeout. It does not validate the `operation` field even though examples include it. The `approval` field is not an independent authorization barrier; it is merely a JSON value checked for membership in two strings. The customer release must document the trust boundary and enforce the intended schema.

### 7. Shell execution is not sandboxed

Commands execute through `bash -lc` with the Termux app user's permissions. There is no general-purpose sandbox. A party able to modify the command branch may be able to run arbitrary commands accessible to Termux. Private repository defaults, tightly controlled write access and transparent warnings are mandatory.

## Existing behavior worth preserving

- Local listener binds to `127.0.0.1:18766`.
- GitHub Actions obtains an OIDC token with audience `termux-push-bridge`.
- The daemon validates issuer, audience, signature, repository, branch/ref, event and time claims.
- The workflow dispatches an event to the HTTPS tunnel; it does not rely on a polling loop.
- The daemon fetches the command at the exact pushed commit SHA.
- One active command is allowed at a time.
- The local journal prevents duplicate command IDs and old sequence values.
- Result ID/sequence/status/exit code must be checked; HTTP 202 is only acceptance.

## Tunnel registration detail

The current setup script has a separate `pushbridge register` operation using SSH to `link@proxy.tunnl.gg`. The daemon uses a separate `stable@proxy.tunnl.gg` reverse-tunnel connection. This is not completed by GitHub authorization and must remain a distinct customer onboarding step. Revalidate the provider's current host-key fingerprint and registration instructions before copying this behavior.

## Required refactor before release

1. Remove legacy config/PAT discovery.
2. Parameterize repository, branch, command path, result path and workflow path.
3. Choose one tunnel URL source and update it consistently.
4. Remove unused HMAC code/config or implement and test a clearly specified mechanism; do not print secrets.
5. Persist replay controls safely and test restart/concurrency behavior.
6. Validate the complete command schema, including operation.
7. Define repository privacy and controller write-access policy.
8. Add automated tests for normal, duplicate, replay, timeout, restart, 502, 409 and failed-result-publication paths.


## Mandatory migration isolation rule

The audited implementation is a reference for protocol behavior only. Customer provisioning must not copy any maintainer-specific configuration or runtime state. The migration must extract reviewed source files into an allowlisted payload and exclude all credentials, tokens, private keys, local config, tunnel registration data, logs, journals, replay state and caches. Every customer gets a separate GitHub CLI login, SSH key pair, tunnel registration, device identity, local state and repository. Run secret scanning on the exact staged payload before committing it to the customer's public repository; fail closed on any suspected secret.
