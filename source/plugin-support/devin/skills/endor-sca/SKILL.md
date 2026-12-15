---
name: endor-sca
description: "After a manifest or lockfile change, check the dependency with Endor Labs for vulnerabilities and upgrade or replace unsafe packages."
triggers: ["user", "model"]
---

# Software Composition Analysis (SCA) Rule (Endor Labs MCP server)

This project uses Endor Labs for automated dependency (SCA) scanning, integrated through the MCP server.

## When to run

Invoke this skill automatically immediately after a manifest or lockfile (for example `package.json` or `go.mod`) is created or modified, before continuing with other work.

## Workflow

1. Diff the changed manifests and lockfiles to identify every **added or changed** package and version.
2. For **each** added or changed package+version, run `endor-cli-tools` using the `check_dependency_for_vulnerabilities` tool through the MCP server.
3. Provide the **ecosystem**, **dependency name**, and **version** on every tool call.
4. If a vulnerability or error is identified:
  - Upgrade to the suggested safe version, or
  - Replace the dependency with a non-vulnerable alternative.
5. Re-run the check using `endor-cli-tools` for each remediated package to confirm the issue is resolved.

## Notes

- All scans must be performed using the MCP server integration (`endor-cli-tools`). Do not invoke `endorctl` directly.
- Do not stop after the first package; a lockfile update can change many dependencies and each one must be checked.
