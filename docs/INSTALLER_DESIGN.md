# Installer design and provisioning flow

**Status:** design baseline, 7 December 2026. This document describes the intended implementation; unchecked steps are not implemented yet.

## 1. Product boundary

The installer creates a separate PushBridge instance for each customer. It must not clone or reuse the developer's live repository, token, SSH key, tunnel URL, local config or task journal.

The existing event-driven implementation in `Romangold999/termux-bridge`, branch `push-bridge`, is the protocol reference only. The installer repository is a separate project.

## 2. Target customer experience

1. Customer opens Termux on Android and runs the published installer command.
2. Installer verifies that it is running inside Termux, checks Android architecture and available storage, and explains required Android companion apps.
3. Installer checks required command-line tools and installs only missing packages after displaying the package plan.
4. Installer starts GitHub App Device Flow. Customer opens `https://github.com/login/device`, enters the short-lived user code and approves the app.
5. Installer receives a user access token, checks the authenticated account and required permissions, and stores credentials with restrictive local file permissions. No token is printed or committed.
6. Installer asks whether the new personal repository should be private or public; default should be private.
7. Installer creates a dedicated repository under the customer's GitHub account and uploads the reviewed bridge source, workflow and configuration templates.
8. Installer generates a new Ed25519 SSH key pair locally. The private key remains on the customer's device. It verifies the tunnl.gg server host key against a pinned fingerprint before registration.
9. Customer completes the tunnl.gg registration flow (email/browser confirmation may be required). This step must be explained as a separate provider registration, not implied to be covered by GitHub authorization.
10. Installer configures the customer's repository and workflow with the actual tunnel URL, enables the required GitHub Actions permissions, and starts the daemon.
11. Installer performs an end-to-end health and command test, waits for the matching result ID/sequence, and only then reports success.

## 3. GitHub authorization

Use a dedicated GitHub App owned by the product maintainer. Enable Device Flow in the app settings. The public Client ID may be included in the installer; the App private key must never be embedded in the installer or distributed to customers.

The Device Flow sequence is:
- POST to `https://github.com/login/device/code` with the app Client ID;
- show `user_code` and `verification_uri` to the customer;
- poll `https://github.com/login/oauth/access_token` at or above the returned interval;
- handle `authorization_pending`, `slow_down`, `expired_token`, `access_denied` and network failures;
- store the returned user access token and refresh token securely;
- refresh expiring access tokens and handle revocation/refresh-token expiry.

The GitHub App token is not a GitHub Actions OIDC token. The former authorizes provisioning API calls; the latter authenticates workflow-to-device dispatch at runtime.

### Permission baseline to validate

Request only the minimum permissions that the tested API sequence needs:
- **Repository creation: write** for the authenticated-user repository creation endpoint (verify the exact permission label in the current GitHub App settings);
- repository **Contents: write** to create/update bridge files;
- repository **Workflows: write** if the installer must create or update workflow files through the Contents API;
- repository **Actions: read** only if required for end-to-end run inspection;
- repository **Metadata: read** (GitHub's baseline repository metadata permission).

The current GitHub permissions reference lists `POST /user/repos` under **Repository creation: write**. The repository-creation endpoint documentation also lists an Administration-write alternative; prefer the narrower Repository creation permission when GitHub accepts it. The Contents endpoint requires Contents write, and workflow-file writes may additionally require Workflows write. Confirm the final combination by inspecting GitHub's `X-Accepted-GitHub-Permissions` response header and testing on a disposable account. Do not request broad Administration access merely to create repositories. A user access token is limited by both the app's granted permissions and the user's own permissions.

## 4. Per-customer repository model

Each customer gets:
- their own repository, private by default;
- a dedicated branch for the event-driven bridge (initially `push-bridge`);
- their own `command.json` and `result.json`;
- their own workflow with OIDC permission `id-token: write`;
- their own SSH key and tunnel URL;
- their own local config, logs and replay-protection journal.

The repository owner/name and branch must be configuration values passed into the daemon. Do not hardcode `Romangold999/termux-bridge` in the customer runtime.

Never put customer tokens, private keys, passwords, refresh tokens or personal data in Git. Command and result JSON must be treated as visible to anyone with repository read access; private repositories are the default, but are not an end-to-end encrypted secret store.

## 5. Runtime protocol to preserve

The intended chain remains:
1. Controller writes one `ready` command to the configured repository.
2. GitHub Actions runs on a push to the configured branch.
3. Workflow requests a GitHub OIDC token with audience `termux-push-bridge`.
4. Workflow sends the event to the customer's HTTPS tunnl.gg endpoint.
5. Termux daemon verifies JWT issuer, audience, signature, repository, branch/ref, event, time claims and replay controls.
6. Daemon fetches the command from the exact pushed commit SHA and validates ID, sequence, command and timeout.
7. Daemon executes the command in Termux and publishes the result.
8. Controller verifies matching ID, sequence, status and exit code before acknowledging or reporting success.

HTTP 202 means accepted, not completed. No polling daemon is planned; GitHub Actions event dispatch triggers the device.

## 6. Tunnel onboarding

The customer tunnel is a separate registration:
- generate an Ed25519 key pair on-device;
- pin and verify the tunnl.gg SSH host key before sending the public key;
- run the documented registration command;
- guide the customer through any browser/email verification;
- establish reverse forwarding to the local listener;
- validate the returned HTTPS URL and persist it locally;
- update the customer's workflow URL using the GitHub API and the current blob SHA.

The installer must not hardcode the developer's current tunnel URL. It must not silently trust a host key returned by an unverified network connection. The current legacy implementation contains a pinned host key/fingerprint; re-check the provider's current published fingerprint before reusing it.

## 7. Android and Termux constraints

- The target is Android + Termux; no root access is assumed.
- The Termux:API and Termux:Boot Android apps cannot be silently installed by a Termux shell script. Detect them and show official installation guidance if a selected feature needs them.
- Termux package installation is separate from installing Android companion APKs.
- Android battery/background restrictions may interrupt the daemon; the installer must explain the limits and offer supported recovery/status commands.
- Do not claim guaranteed 24/7 execution.

## 8. Installer implementation stages

1. **Preflight:** detect Termux, Android, ABI, storage, network and required commands.
2. **Dependencies:** present and install missing Termux packages (Python, Git, OpenSSH, curl and only verified runtime dependencies).
3. **Authorization:** GitHub App Device Flow with expiry, rate-limit and refresh handling.
4. **Repository provisioning:** create private repository, branch, files and workflow permissions.
5. **Tunnel provisioning:** generate key, verify host key, register, capture URL.
6. **Configuration:** write local config atomically with restrictive permissions.
7. **Service lifecycle:** install CLI, start/stop/status/logs, no accidental restart.
8. **Verification:** health check plus a harmless unique end-to-end command and matching result verification.
9. **Recovery/update:** idempotent rerun, backup, rollback and explicit handling of partial setup.

## 9. Current blockers

- The product's GitHub App has not yet been registered/configured in this repository's implementation context; Client ID is not yet available.
- Customer repository creation and exact app permissions have not yet been tested with a separate GitHub account.
- The existing daemon hardcodes the developer repository and branch and reads a token from a legacy config; it needs a customer-safe refactor.
- Tunnel registration and URL update need a clean idempotent implementation.
- Existing code has known security/reliability gaps documented in the source architecture audit; these must be fixed or explicitly accepted before release.
