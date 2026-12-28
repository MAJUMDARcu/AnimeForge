# Security

AnimeForge uses repository secrets and a persisted third-party browser context. Never commit API keys, Google account credentials, cookies, project access URLs or cloud browser connection URLs. Use a dedicated context for this project, and grant collaborators access only if you trust them to operate workflows.

If a secret or context is exposed, revoke the Browserbase API key and invalidate the context before creating a replacement. Review GitHub Actions logs and provider usage.

For a vulnerability, use GitHub's private vulnerability reporting feature if enabled, or contact the maintainer privately. Avoid posting exploits or secrets in public issues.
