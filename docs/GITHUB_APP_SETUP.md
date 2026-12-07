# GitHub App setup — retired design

This document belongs to the first prototype and is retained for historical context only.

**Current decision (7 December 2026): do not create or configure a product-owned GitHub App.**

The customer installer now uses the official GitHub CLI:
1. Termux bootstrap installs `gh` using `pkg`.
2. The customer signs in using `gh auth login` and GitHub's device/browser flow.
3. The CLI creates a **public** repository using `gh repo create --public`.
4. The installer verifies that GitHub reports `private=false` and `visibility=public`.

GitHub Actions OIDC remains part of the runtime dispatch design. It is not a GitHub App and does not replace GitHub CLI login.

The old `github_auth.py` Device Flow prototype is currently unused by the customer path and will be removed after the migration tests are complete. Do not configure an App Client ID or distribute an App private key.
