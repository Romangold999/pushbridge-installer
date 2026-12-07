# Installer test plan

No public release should be marked ready until the critical tests below pass on a disposable GitHub account and a separate Android device.

## A. Environment preflight

- [ ] Reject execution outside Termux with a clear explanation.
- [ ] Detect Android version, ABI and architecture.
- [ ] Detect insufficient free storage and stop before making changes.
- [ ] Detect missing packages and show an accurate install plan.
- [ ] Install only required missing packages; rerunning is idempotent.
- [ ] Detect Termux:API and Termux:Boot without claiming a shell script can install their Android apps.

## B. GitHub Device Flow

- [ ] Start Device Flow with the configured public Client ID.
- [ ] Display the verification URL and user code clearly.
- [ ] Respect the server-provided polling interval.
- [ ] Handle pending, slow_down, expired, denied and network error responses.
- [ ] Never log device_code, access_token or refresh_token.
- [ ] Verify the authenticated account identity.
- [ ] Verify the exact required permissions before creating resources.
- [ ] Refresh expiring access tokens and handle revoked/expired refresh tokens.
- [ ] Confirm a user with insufficient privileges receives a useful error.

## C. Repository provisioning

- [ ] Create a private repository by default.
- [ ] Allow public visibility only after an explicit user choice.
- [ ] Create the expected branch and required files.
- [ ] Create/update workflow files only with the required permission.
- [ ] Enable minimal Actions permissions, including OIDC token issuance.
- [ ] Do not write credentials or private keys to Git.
- [ ] Rerun after partial failure without duplicating repositories or corrupting files.

## D. Tunnel registration

- [ ] Generate a unique Ed25519 key for the test account.
- [ ] Reject an unexpected server host key.
- [ ] Complete provider registration using the customer's own key.
- [ ] Capture and validate the customer's HTTPS tunnel URL.
- [ ] Update the workflow URL with the current file SHA.
- [ ] Recover cleanly from provider outage, registration cancellation and URL change.

## E. Daemon and end-to-end dispatch

- [ ] Daemon uses configured repository/branch, not developer constants.
- [ ] Listener binds only to loopback.
- [ ] OIDC issuer, audience, signature, repository, ref, event and time claims are validated.
- [ ] Replay and duplicate command protection survives daemon restart.
- [ ] One active command at a time; concurrent event receives a safe response.
- [ ] Exact pushed commit SHA is used to fetch command data.
- [ ] Harmless command returns matching ID and sequence.
- [ ] Non-zero exit, timeout, network failure and result publication failure are reported accurately.
- [ ] HTTP 202 is never presented as proof of command completion.

## F. Security and recovery

- [ ] Config and private key permissions are restrictive.
- [ ] Tokens never appear in logs, shell history, Git history or workflow output.
- [ ] Repository privacy is verified after creation.
- [ ] Backup and rollback are tested.
- [ ] Stop/status/logs work without destructive side effects.
- [ ] Android battery optimization and background limitations are documented.
- [ ] No changes are made to unrelated apps or user files.

## Release gate

Release only when all critical tests pass, known limitations are documented, and a clean install has been repeated successfully from a fresh Termux environment. Until then, mark the project **early development / not ready for installation**.
