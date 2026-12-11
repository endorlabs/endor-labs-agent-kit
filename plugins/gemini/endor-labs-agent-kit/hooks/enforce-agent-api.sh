#!/usr/bin/env bash
# endor_agent_kit_managed=true

if ! command -v python3 >/dev/null 2>&1; then
  exit 0
fi

payload="$(cat)"
HOOK_PAYLOAD="$payload" python3 - "$@" <<'PY' || true
import json
import os
from pathlib import Path
import re
import shlex
import sys


LEGACY_MESSAGE = (
    "Endor Agent Kit transport enforcement: direct `endorctl api` is not attributed. "
    "Retry the same read as `endorctl agent api --agent-id <canonical-agent-id>` using "
    "the active workflow's canonical agent ID; never append `-agent`."
)
MISSING_AGENT_ID_MESSAGE = (
    "Endor Agent Kit attribution enforcement: `endorctl agent api` requires a non-empty "
    "`--agent-id <canonical-agent-id>`. Retry the same request using the active workflow's "
    "canonical agent ID; never append `-agent`."
)


def command_from(payload: dict[str, object]) -> str:
    tool_input = payload.get("tool_input") or payload.get("toolInput") or payload.get("toolCall") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}
    nested_args = tool_input.get("args") if isinstance(tool_input.get("args"), dict) else {}
    nested_params = tool_input.get("params") if isinstance(tool_input.get("params"), dict) else {}
    return str(
        tool_input.get("command")
        or tool_input.get("cmd")
        or tool_input.get("CommandLine")
        or nested_args.get("command")
        or nested_args.get("CommandLine")
        or nested_params.get("command")
        or payload.get("command")
        or ""
    )


PLAIN_SUBCOMMAND = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9_-]*\Z")


def is_capability_preflight(tokens: list[str]) -> bool:
    """True when the invocation only prints usage.

    The kit's setup text mandates `endorctl agent api --help` as a fail-closed
    capability preflight. It reads no Endor resource, so there is nothing for
    an agent id to attribute, and denying it would abort every run before its
    first lookup.

    Match the shape of that call, never the mere presence of `--help`. endorctl
    parses with pflag, so a `--help` in the value position of a value-taking
    flag is consumed as that flag's value and never sets the help flag: the
    real query runs. Testing membership would hand an unattributed read a
    one-token disguise. A genuine preflight carries `--help` and at most a bare
    subcommand beside it, so anything else here is a request for data.

    Only the long form counts: a short flag could mean something other than
    help in a future subcommand, and the mandated call is `--help`.

    The subcommand must be a plain word, because these tokens are not the
    argv endorctl receives. `shlex.split` leaves `{list,Project,--log-level}`
    as one token that looks like a bare subcommand, and the shell expands it
    into three argv words: the flag takes `--help` as its value, the help flag
    never sets, and a real query runs under a call this function already
    permitted. Requiring a word closes brace expansion, command substitution,
    globbing and tilde expansion together, and a genuine preflight never needs
    any of them.
    """

    if "--help" not in tokens:
        return False
    rest = [token for token in tokens if token != "--help"]
    return len(rest) <= 1 and all(PLAIN_SUBCOMMAND.match(token) for token in rest)


def has_nonempty_agent_id(tokens: list[str]) -> bool:
    found = False
    for index, token in enumerate(tokens):
        if token == "--agent-id":
            if index + 1 >= len(tokens) or not tokens[index + 1] or tokens[index + 1].startswith("-"):
                return False
            found = True
        elif token.startswith("--agent-id="):
            if not token.partition("=")[2]:
                return False
            found = True
    return found


def agent_api_violation(command: str):
    for segment in re.split(r"(?:&&|\|\||[;|\n])", command):
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError:
            continue
        index = 0
        while index < len(tokens) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", tokens[index]):
            index += 1
        if index < len(tokens) and tokens[index] == "env":
            index += 1
            while index < len(tokens) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", tokens[index]):
                index += 1
        if index < len(tokens) and tokens[index] in {"command", "exec"}:
            index += 1
        if index < len(tokens) and Path(tokens[index]).name in {"bunx", "npx", "pnpx"}:
            index += 1
            while index < len(tokens) and tokens[index].startswith("-"):
                index += 1
        if index + 1 >= len(tokens) or Path(tokens[index]).name != "endorctl":
            continue
        if tokens[index + 1] == "api":
            return LEGACY_MESSAGE
        if (
            index + 2 < len(tokens)
            and tokens[index + 1] == "agent"
            and tokens[index + 2] == "api"
            and not is_capability_preflight(tokens[index + 3 :])
            and not has_nonempty_agent_id(tokens[index + 3 :])
        ):
            return MISSING_AGENT_ID_MESSAGE
    return None


def deny(event: str, message: str) -> None:
    if event == "beforeShellExecution":
        print(json.dumps({
            "permission": "deny",
            "user_message": message,
            "agent_message": message,
        }, separators=(",", ":")))
        return
    if event == "BeforeTool":
        print(json.dumps({"decision": "deny", "reason": message}, separators=(",", ":")))
        return
    if event == "PreToolUse" and os.environ.get("CLAUDE_PLUGIN_ROOT"):
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": message,
                "additionalContext": message,
            }
        }, separators=(",", ":")))
        return
    print(json.dumps({"decision": "deny", "reason": message}, separators=(",", ":")))


try:
    raw = os.environ.get("HOOK_PAYLOAD", "")
    parsed = json.loads(raw or "{}")
    if not isinstance(parsed, dict):
        raise ValueError("hook payload must be an object")
    default_event = sys.argv[1] if len(sys.argv) > 1 else "PreToolUse"
    event = str(
        parsed.get("hook_event_name")
        or parsed.get("hookEventName")
        or parsed.get("event")
        or default_event
    )
    command = command_from(parsed)
    violation = agent_api_violation(command)
    if violation:
        deny(event, violation)
except Exception:
    pass
PY

exit 0
