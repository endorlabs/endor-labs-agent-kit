# Endor Labs — Devin plugin

Devin Marketplace package for the Endor Labs MCP server (`endor-cli-tools`).

## Prerequisites

- Endor Labs **Developer Edition is not supported** with Devin. Use an **Enterprise** namespace.
- For `security_review`, enable **AI security code review** for the namespace and set `MCP_ENDOR_SCAN_PATH` to the absolute repository checkout root.
- Export Endor credentials in the Devin session environment (endorctl reads these automatically; do not pass them on the MCP command line):
  - `ENDOR_NAMESPACE`
  - `ENDOR_API_CREDENTIALS_KEY`
  - `ENDOR_API_CREDENTIALS_SECRET`

## MCP launch

```text
npx -y endorctl ai-tools mcp-server
```

## Skills

| Skill | When to run |
| --- | --- |
| `endor-sast` | After file changes / before session end — local SAST scan |
| `endor-sca` | After manifest or lockfile changes — per-package vulnerability checks |
| `endor-secrets` | After file changes / before session end — secrets scan with rotate/revoke |

## Links

- Homepage: https://www.endorlabs.com
- Repository: https://github.com/endorlabs/ai-plugins
- Devin MCP docs: https://docs.endorlabs.com/setup-deployment/mcp/devin
