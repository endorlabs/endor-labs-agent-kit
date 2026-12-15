---
name: endor-sast
description: "Before ending a session after file changes, run Endor Labs SAST on absolute repository paths and fix confirmed issues."
triggers: ["user", "model"]
---

# Static Application Security Testing (SAST) Rule (Endor Labs MCP server)

This project uses Endor Labs for automated SAST, integrated through the MCP server.

## When to run

Invoke this skill automatically after repository files are modified, and before ending an agent session when those edits may introduce code issues.

## Workflow

1. Run `endor-cli-tools` using the `scan` tool through the MCP server to perform SAST scans.
2. Pass `scan_types: ["sast"]` and `scan_options.diff_scope: "local"` so only changed files are scanned.
3. Pass the absolute repository checkout root as the scan path. If `MCP_ENDOR_SCAN_PATH` is set in the environment, that value overrides the path argument—ensure it points at the absolute repo root.
4. If any vulnerabilities or errors are found:
  - Present the issues to the user.
  - Recommend and apply appropriate fixes (e.g., input sanitization, validation, escaping, secure APIs).
5. Save scan results and remediation steps in a security log or as comments for audit purposes.

## Notes

- All scans must be performed using the MCP server integration (`endor-cli-tools`). Do not invoke `endorctl` directly.
- Do not invoke Opengrep directly.
