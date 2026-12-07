# Installer test plan

Repository CI and code-level tests are run during implementation. The separate-device tests below are intentionally deferred until a disposable Android device and GitHub account are available. Do not confuse passing unit tests with end-to-end validation.

## A. Termux bootstrap
- [x] Reject execution outside Termux.
- [x] Detect Android version and ABI.
- [x] Install required packages before invoking GitHub CLI.
- [x] Verify git, python, ssh, curl and gh.
- [x] Stop safely on package-manager failure.
- [ ] Verify clean Termux install and rerun behavior on a disposable device.

## B. GitHub CLI authorization
- [x] Install GitHub CLI through Termux package manager.
- [x] Use official GitHub CLI Device Flow login.
- [x] Verify account identity using `gh api user`.
- [x] Do not print or copy OAuth tokens.
- [ ] Confirm fresh-account authorization and requested scopes on a disposable account.

## C. Public repository provisioning
- [x] Create repositories with the public flag only.
- [x] Verify GitHub reports private=false and visibility=public.
- [x] No private repository option or fallback.
- [x] Provision the customer branch and expected runtime files from an allowlist.
- [x] Scan the exact allowlisted payload before staging.
- [ ] Verify actual creation and rerun/recovery against a disposable account.
- [ ] Audit Git history for accidental credentials or personal data.

## D. Automatic anonymous tunnel
- [x] Generate a unique Ed25519 key pair with restrictive private-key permissions.
- [x] Verify the pinned tunnl.gg host key fingerprint.
- [x] Use `proxy.tunnl.gg` anonymous random-URL mode; no account, browser or interactive registration.
- [x] Capture and validate the customer's HTTPS tunnel URL from JSON-line SSH output.
- [x] Publish the URL to the customer repository and retry publication after transient GitHub API failures.
- [x] Start the daemon automatically from the one-command installer and wait for URL publication.
- [ ] Confirm anonymous connection, URL rotation and reconnect behavior on a disposable device.
## E. Daemon and OIDC dispatch
- [x] Listener binds only to loopback.
- [x] Validate OIDC issuer, audience, signature, repository, ref, subject, event and time claims.
- [x] Persist OIDC JTI replay protection across daemon restarts.
- [x] Persist command ID and sequence replay protection.
- [x] Fetch command content at the exact pushed commit SHA.
- [x] Enforce command size and timeout bounds.
- [x] Record interrupted commands without replaying them after restart.
- [ ] Verify harmless command dispatch and matching result on a disposable device.

## F. Security and release
- [x] Explain public command/result visibility and lack of shell sandbox.
- [x] Keep credentials and private keys out of the customer repository payload.
- [x] Restrict local config, journal, replay file and private-key permissions.
- [ ] Verify tokens never appear in logs, shell history, Git history or workflow output.
- [ ] Test stop/status/logs and Android battery/background behavior on-device.
- [ ] Complete final security review and tag a tested release.

Release only after a clean install from fresh Termux passes the full end-to-end test suite.
