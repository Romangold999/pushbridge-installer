# Security policy

## Status

PushBridge Installer is under active development and is not production-ready or security-audited.

## Credential rules

- Never commit GitHub access tokens, OAuth credentials, SSH private keys, tunnel credentials, passwords, cookies or personal data.
- Never ask a customer to paste a token into ChatGPT, an issue, a log or a repository file.
- The customer authenticates locally with the official GitHub CLI. Never copy the maintainer's `gh` session to another device.
- Do not print credentials in terminal output, logs, workflow output or error messages.
- Do not include secrets in command/result JSON. Public GitHub files are readable by everyone and are not end-to-end encrypted.

## Public repository requirement

- Every customer PushBridge repository must be public. The installer must not offer private visibility or silently accept a private result.
- Public repositories expose source, commits, workflow files, command/result JSON and operational metadata. Explain this before provisioning.
- Never store credentials, private keys, personal data or secrets in the repository.
- Public GitHub Actions runner usage is subject to GitHub's current product limits and policies; do not promise that every related service is unlimited or free.

## Device and shell boundary

PushBridge executes shell commands with the Termux app user's permissions. It is not a shell sandbox and does not provide root isolation. A controller with write access to the configured command branch may be able to cause commands to execute. Validate OIDC claims and every command.

## GitHub and OIDC

- Use GitHub CLI Device Flow for user authorization and repository provisioning; no dedicated product GitHub App is required.
- GitHub Actions OIDC is a separate runtime identity mechanism.
- Bind OIDC validation to the expected issuer, audience, repository, branch/ref, event and time claims.
- Pin third-party GitHub Actions to immutable commit SHAs.
- Never place tokens in workflow YAML, repository variables, command files or commits.

## Tunnel security

- Generate a unique Ed25519 key pair for every customer installation.
- Keep the private key local with mode 0600.
- Verify tunnl.gg host key against a trusted, current fingerprint.
- Do not accept an unknown host key automatically.

## Safe development

- Test on a disposable GitHub account and separate Android/Termux device.
- Do not test by changing the maintainer's active PushBridge installation.
- Never claim installation success without verifying the exact end-to-end command ID, sequence and exit code.


## Per-customer isolation (mandatory)

Every installation must create and use its own customer identity and state. Never copy or reuse the maintainer's or another customer's:
- GitHub CLI credential store, OAuth/access/refresh tokens or authenticated session;
- SSH private/public key pair;
- tunnl.gg account session, registration, tunnel URL or host-specific configuration;
- local config, device identifier, command journal, replay cache or runtime state;
- GitHub repository secrets, workflow credentials or personal data.

Generate a fresh SSH key pair and device identity for each installation. Keep private material on that customer's device with restrictive filesystem permissions. Authenticate the customer's GitHub account locally through their own GitHub CLI Device Flow. Any provider-side registration must be performed for that customer, not borrowed from the maintainer.

## Safe source transfer

Build customer repositories from a reviewed allowlist of source files and templates. Never copy the maintainer's home directory, whole working tree, `.git` directory or runtime folders. Exclude environment files, credential stores, private keys, local configs, logs, journals, caches and test secrets. Run automated secret scanning on the exact staged payload before committing. If a potential secret is detected, stop and require review; do not silently redact and continue.

The customer repository is public. Treat every committed byte, workflow log, command and result as public. Do not put customer secrets into repository files or command/result payloads. Prefer GitHub Actions OIDC over long-lived credentials. If a repository secret is strictly required, create it only in that customer's repository through an explicit, verified customer-authorized step.

A reinstall/update may preserve the same customer's local credentials only after confirming the target account, repository and device identity. A new customer install always starts with fresh state.
