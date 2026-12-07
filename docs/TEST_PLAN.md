# Installer test plan

No public release should be marked ready until critical tests pass on a disposable GitHub account and a separate Android device.

## A. Termux bootstrap

- [ ] Reject execution outside Termux with a clear explanation.
- [ ] Detect Android version, ABI and architecture.
- [ ] Run `pkg update` and install required missing packages before invoking GitHub CLI.
- [ ] Verify `git`, `python`, `ssh`, `curl` and `gh` are available after installation.
- [ ] Stop safely on package-manager failure.
- [ ] Rerunning is idempotent and does not kill or overwrite an existing PushBridge service.

## B. GitHub CLI authorization

- [ ] Confirm fresh Termux has no `gh` before bootstrap and bootstrap installs it.
- [ ] Run `gh auth login` using the browser/device-code flow.
- [ ] Verify account identity using `gh api user`.
- [ ] Never print, copy or commit the user's OAuth token.
- [ ] Explain the permissions/scopes requested by GitHub CLI.

## C. Public repository provisioning

- [x] Unit-test public repository request payload and reject private response.
- [ ] Create a public repository against a disposable GitHub account.
- [ ] Verify GitHub reports `private=false` and `visibility=public`.
- [ ] Ensure there is no private repository option or fallback.
- [ ] Create expected branch and required files.
- [ ] Rerun after partial failure without duplicating repositories or corrupting files.
- [ ] Confirm no credentials, private keys or personal data appear in Git history.

## D. Tunnel registration

- [x] Generate a unique Ed25519 key pair.
- [x] Reject an unexpected server host key fingerprint during local initialization.
- [ ] Complete provider registration using the customer's own key.
- [ ] Capture and validate the customer's HTTPS tunnel URL.
- [ ] Update workflow URL using the current file SHA.
- [ ] Recover cleanly from provider outage or registration cancellation.

## E. Daemon and end-to-end dispatch

- [x] Daemon uses configured repository/branch, not developer constants.
- [ ] Listener binds only to loopback.
- [ ] OIDC issuer, audience, signature, repository, ref, event and time claims are validated.
- [ ] Replay and duplicate command protection survives daemon restart.
- [ ] Exact pushed commit SHA is used to fetch command data.
- [ ] Harmless command returns matching ID and sequence.
- [ ] HTTP 202 is never presented as proof of command completion.

## F. Security and release

- [ ] Public repository privacy implications are explained to every user.
- [ ] Public command/result files contain no secrets or personal data.
- [ ] Config and private key permissions are restrictive.
- [ ] Tokens never appear in logs, shell history, Git history or workflow output.
- [ ] Backup, rollback, stop/status/logs and uninstall are tested.
- [ ] Android battery/background limitations are documented.

Release only after a clean install from fresh Termux has passed the full test suite.
