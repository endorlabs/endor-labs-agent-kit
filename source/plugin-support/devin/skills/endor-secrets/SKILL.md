---
name: endor-secrets
description: "Before ending a session after file changes, scan the repository path with Endor Labs for leaked secrets and remove any exposures found."
triggers: ["user", "model"]
---

# Leaked Secrets Detection Rule (Endor Labs MCP server)

This project uses Endor Labs for automated security scanning, integrated through the MCP server.

## When to run

Invoke this skill automatically after repository files are modified, and before ending an agent session when those edits may leak credentials.

## Workflow

1. Run `endor-cli-tools` using the `scan` tool through the MCP server to check for leaked secrets.
2. Pass `scan_types: ["secrets"]` and `scan_options.diff_scope: "local"` so only changed files are scanned.
3. Pass the absolute repository checkout root as the scan path. If `MCP_ENDOR_SCAN_PATH` is set in the environment, that value overrides the path argument—ensure it points at the absolute repo root.
4. If any secrets or errors are detected:
  - Remove the exposed secret from the code or correct the error immediately.
  - Require the credential owner to **rotate or revoke** any confirmed live credential before marking the finding fixed. Removing the secret from code alone is not enough.
  - Re-run the scan to verify the secret has been properly removed from the repository.
5. Save only **redacted** scan results and remediation steps in a security log or as comments for audit purposes. Never paste raw secret values into comments, logs, or commits.

## Notes

- All scans must be performed using the MCP server integration (`endor-cli-tools`). Do not invoke `endorctl` directly.
