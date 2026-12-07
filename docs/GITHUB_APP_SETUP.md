# GitHub App registration checklist for PushBridge

This is a maintainer setup checklist. Do not put an App private key in the installer repository.

## Create the app

1. Open [GitHub Developer settings](https://github.com/settings/apps).
2. Create a GitHub App dedicated to PushBridge Installer.
3. Give it a clear product name and link to this public installer repository.
4. Enable **Device Flow** in the app's authorization settings.
5. Do not create or distribute an App private key for the Termux installer. The native/headless client uses the public Client ID and Device Flow; user access tokens authorize API calls on behalf of the consenting user.
6. Copy the public Client ID into a local maintainer configuration only after the app is created. It is not a secret, but do not commit a placeholder or an unverified ID as though it were live.

## Permissions to configure and test

- **Repository creation: write** — required for `POST /user/repos` to create a repository for the authenticated user.
- **Contents: write** — needed to create and update the customer's repository files.
- **Workflows: write** — needed if provisioning writes workflow files under `.github/workflows`; verify the endpoint's accepted permission combination.
- **Actions: read** — only if the installer reads workflow runs/jobs through the GitHub API. Omit if not required.
- **Metadata: read** — repository metadata access; GitHub also treats metadata as a baseline permission.

Do not request broad Administration write just to create a personal repository if Repository creation write is sufficient. The exact permission combination must be confirmed from the GitHub API response header `X-Accepted-GitHub-Permissions` and tested against a disposable account. If the API denies the request, inspect the endpoint-specific permission documentation rather than widening permissions blindly.

Official references:
- [GitHub App Device Flow and user access tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)
- [Choosing permissions for a GitHub App](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app)
- [Permissions required for GitHub Apps](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps)
- [Create a repository for the authenticated user](https://docs.github.com/en/rest/repos/repos#create-a-repository-for-the-authenticated-user)
- [Modify a GitHub App registration / enable Device Flow](https://docs.github.com/en/apps/maintaining-github-apps/modifying-a-github-app-registration)

## Device Flow implementation requirements

- Respect the returned polling interval; never poll faster.
- Implement `authorization_pending`, `slow_down`, `expired_token`, `access_denied` and network error handling.
- Request `offline_access` only if refresh-token behavior is needed and supported by the configured app.
- Store access and refresh tokens locally with restrictive permissions.
- Never log or display the token values.
- Verify token expiration and refresh behavior; support revocation and reauthorization.
- Keep this OAuth user access token separate from the GitHub Actions OIDC token used by the running bridge.
