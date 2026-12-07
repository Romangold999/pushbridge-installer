# Security policy

## Status

PushBridge Installer is under active development. It is not yet a security-audited or production-ready installer. Do not use it to provision a device containing sensitive data until a reviewed release is available.

## Credential rules

- Never commit GitHub access tokens, refresh tokens, App private keys, SSH private keys, tunnl.gg credentials, passwords, cookies or personal data.
- Never ask a customer to paste a token into ChatGPT, an issue, a log or a repository file.
- A GitHub App Client ID is public configuration; an App private key is not.
- Customer GitHub credentials must remain local to that customer's device and use restrictive file permissions (directory mode 0700, token file mode 0600). The current prototype stores tokens as local JSON; file permissions are not encryption. A future Android-native integration may use Android Keystore, but Termux shell storage must not be described as encrypted.
- Do not reuse the maintainer's authenticated GitHub CLI session or PushBridge credentials for customers.
- Do not print credentials in terminal output, logs, workflow output or error messages.
- Do not include secrets in command/result JSON. GitHub command/result files are not end-to-end encrypted.

## Device and shell boundary

PushBridge executes shell commands with the Termux app user's permissions. It is not a shell sandbox and does not provide root isolation. A controller with write access to the configured command branch may be able to cause commands to execute. Repository access and workflow permissions are therefore security-sensitive.

## GitHub repository defaults

- Create customer repositories as private by default.
- Use the minimum GitHub App permissions needed for the provisioning flow.
- Do not request broad Administration permissions when a narrower Repository creation permission is sufficient.
- Keep Actions OIDC audience and repository/ref validation enabled.
- Pin third-party GitHub Actions to immutable commit SHAs.
- Do not enable workflow write permissions beyond what is required.
- Do not put credentials in workflow YAML, repository variables, command files or commits.

## Tunnel security

- Generate a unique Ed25519 key pair for every customer installation.
- Keep the private key local with mode 0600.
- Verify the tunnl.gg SSH host key against a trusted, current fingerprint.
- Do not accept an unknown host key automatically.
- Treat tunnel URLs as routing information, not authentication secrets.

## Safe development

- Test on a disposable GitHub account and a separate Android/Termux test device.
- Keep tests non-destructive and use harmless commands.
- Do not test by changing the maintainer's active PushBridge installation.
- Never claim installation success without verifying the exact end-to-end command ID, sequence and exit code.
- For a suspected vulnerability, do not publish exploit details in an issue before a maintainer has assessed the report.
