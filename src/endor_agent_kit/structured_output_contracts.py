"""Structured output contracts for generated Endor agents."""

from __future__ import annotations

from dataclasses import dataclass
import posixpath
import re
from typing import Any


@dataclass(frozen=True)
class StructuredOutputField:
    """One declared structured output field for an agent."""

    name: str
    kind: str
    required: bool = True


POLICY_OUTPUT_FIELDS = (
    StructuredOutputField(
        "policy_context",
        "object",
    ),
    StructuredOutputField(
        "policy_evaluations",
        "list[object]",
    ),
)


ENUM_FIELD_VALUES: dict[tuple[str, str], tuple[str, ...]] = {
    ("configuration-automation", "onboarding_verdict"): (
        "READY_TO_ONBOARD",
        "PARTIAL_COVERAGE",
        "NOT_ONBOARDED",
        "INSUFFICIENT_DATA",
    ),
    ("dependency-reviewer", "profile"): (
        "package-decision",
        "package-risk",
        "repository-review",
    ),
    ("dependency-reviewer", "verdict"): (
        "SAFE",
        "SAFE_WITH_CONDITIONS",
        "NOT_RECOMMENDED",
        "BLOCKED",
    ),
    ("continuous-pentesting", "validation_verdict"): (
        "CONFIRMED",
        "NOT_CONFIRMED",
        "NOT_ATTEMPTED",
        "INSUFFICIENT_DATA",
    ),
    ("dependency-reviewer", "risk_posture"): (
        "LOW",
        "MODERATE",
        "HIGH",
        "CRITICAL",
        "UNKNOWN",
    ),
}


_BASE_STRUCTURED_OUTPUT_CONTRACTS: dict[str, tuple[StructuredOutputField, ...]] = {
    "ai-sast-remediation": (
        StructuredOutputField("summary", "string"),
        StructuredOutputField("project_resolution", "object"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("verdicts", "list[object]"),
        StructuredOutputField("patches", "list[object]"),
        StructuredOutputField("change_requests", "list[object]"),
        StructuredOutputField("approvals", "list[object]"),
        StructuredOutputField("exception_policies", "list[object]"),
        StructuredOutputField("tickets", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
        StructuredOutputField("task_state", "object", required=False),
    ),
    "cicd-posture": (
        StructuredOutputField("posture_verdict", "enum"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("scope", "object"),
        StructuredOutputField("raw_counts", "object"),
        StructuredOutputField("dimension_scores", "object"),
        StructuredOutputField("score_validation", "object"),
        StructuredOutputField("critical_overrides", "list[object]"),
        StructuredOutputField("endor_findings", "list[object]"),
        StructuredOutputField("github_evidence", "list[object]"),
        StructuredOutputField("local_ci_evidence", "list[object]"),
        StructuredOutputField("recommended_actions", "list[object]"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "dependency-reviewer": (
        StructuredOutputField("profile", "enum"),
        StructuredOutputField("verdict", "enum", required=False),
        StructuredOutputField("conditions", "list[string]", required=False),
        StructuredOutputField("alternatives", "list[string]", required=False),
        StructuredOutputField("risk_posture", "enum", required=False),
        StructuredOutputField("manifests", "list[object]", required=False),
        StructuredOutputField("dependencies_reviewed", "list[object]", required=False),
        StructuredOutputField("findings", "list[object]", required=False),
        StructuredOutputField("strengths", "list[string]", required=False),
        StructuredOutputField("next_checks", "list[string]", required=False),
        StructuredOutputField("recommended_actions", "list[string]", required=False),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "troubleshooting": (
        StructuredOutputField("troubleshooting_verdict", "enum"),
        StructuredOutputField("executive_summary", "object"),
        StructuredOutputField("intake_classification", "object"),
        StructuredOutputField("issue_lanes", "list[object]"),
        StructuredOutputField("affected_resources", "list[object]"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("evidence_summary", "object"),
        StructuredOutputField("root_cause_hypotheses", "list[object]"),
        StructuredOutputField("recommended_actions", "list[object]"),
        StructuredOutputField("validation_plan", "list[object]"),
        StructuredOutputField("support_escalation_packet", "object"),
        StructuredOutputField("data_gaps", "list[string]"),
        StructuredOutputField("future_action_contracts", "list[object]"),
        StructuredOutputField("future_scope", "list[string]"),
    ),
    "continuous-pentesting": (
        StructuredOutputField("validation_verdict", "enum"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("project_resolution", "object"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("findings_under_validation", "list[object]"),
        StructuredOutputField("route_derivations", "list[object]"),
        StructuredOutputField("request_transcript", "list[object]"),
        StructuredOutputField("decision_procedures", "list[object]"),
        StructuredOutputField("authorization_scope", "object"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "findings-browser": (
        StructuredOutputField("findings_verdict", "enum"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("applied_filters", "object"),
        StructuredOutputField("severity_summary", "object"),
        StructuredOutputField("finding_results", "list[object]"),
        StructuredOutputField("pagination", "object"),
        StructuredOutputField("recommended_next_steps", "list[object]"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "malware-responder": (
        StructuredOutputField("incident_verdict", "enum"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("incident_intake", "object"),
        StructuredOutputField("malware_intelligence", "list[object]"),
        StructuredOutputField("affected_package_set", "list[object]"),
        StructuredOutputField("tenant_scope", "object"),
        StructuredOutputField("tenant_exposure_summary", "object"),
        StructuredOutputField("impacted_projects", "list[object]"),
        StructuredOutputField("possible_exposures", "list[object]"),
        StructuredOutputField("ioc_hunting_guidance", "list[object]"),
        StructuredOutputField("remediation_guidance", "list[object]"),
        StructuredOutputField("future_action_contracts", "list[object]"),
        StructuredOutputField("references", "list[object]"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "configuration-automation": (
        StructuredOutputField("onboarding_verdict", "enum"),
        StructuredOutputField("executive_report", "object"),
        StructuredOutputField("report_scope", "object"),
        StructuredOutputField("coverage_summary", "object"),
        StructuredOutputField("github_inventory_summary", "object"),
        StructuredOutputField("github_app_coverage", "object"),
        StructuredOutputField("issue_cohorts", "list[object]"),
        StructuredOutputField("inventory_artifacts", "list[object]"),
        StructuredOutputField("not_onboarded_repositories", "list[object]"),
        StructuredOutputField("onboarded_repositories_with_gaps", "list[object]"),
        StructuredOutputField("onboarded_healthy_repositories", "list[object]"),
        StructuredOutputField("ambiguous_matches", "list[object]"),
        StructuredOutputField("excluded_repositories", "list[object]"),
        StructuredOutputField("recommended_actions", "list[object]"),
        StructuredOutputField("confirmed_org_wide_actions", "list[object]"),
        StructuredOutputField("sampled_prescription_hypotheses", "list[object]"),
        StructuredOutputField("requires_full_inventory_validation", "list[object]"),
        StructuredOutputField("validation_plan", "list[object]"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
        StructuredOutputField("future_scope", "list[string]"),
    ),
    "remediation-planning": (
        StructuredOutputField("summary", "string"),
        StructuredOutputField("project_resolution", "object"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("remediation_options", "list[object]"),
        StructuredOutputField("selected_remediation", "object"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
    "sca-remediation": (
        StructuredOutputField("summary", "string"),
        StructuredOutputField("remediation_candidates", "list[object]"),
        StructuredOutputField("project_resolution", "object"),
        StructuredOutputField("execution_context", "object"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("selected_remediation", "object"),
        StructuredOutputField("uia_evidence", "list[object]"),
        StructuredOutputField("risk_decision", "object"),
        StructuredOutputField("dependency_graph_audit", "object"),
        StructuredOutputField("patch_plan", "list[object]"),
        StructuredOutputField("validation", "list[object]"),
        StructuredOutputField("change_requests", "list[object]"),
        StructuredOutputField("tickets", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
        StructuredOutputField("task_state", "object", required=False),
    ),
    "oss-upgrade-investigator": (
        StructuredOutputField("upgrade_recommendation", "enum"),
        StructuredOutputField("risk_delta", "enum"),
        StructuredOutputField("reasons", "list[string]"),
        StructuredOutputField("breaking_change_notes", "list[string]"),
        StructuredOutputField("next_checks", "list[string]"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
        StructuredOutputField("upgrade_candidates", "list[object]", required=False),
        StructuredOutputField("selected_upgrade", "object", required=False),
        StructuredOutputField("findings_fixed", "integer", required=False),
        StructuredOutputField("findings_introduced", "integer", required=False),
        StructuredOutputField("cia_status", "string", required=False),
        StructuredOutputField("breaking_changes", "list[string]", required=False),
        StructuredOutputField("manifest_files", "list[string]", required=False),
        StructuredOutputField("dependency_delta", "object", required=False),
        StructuredOutputField("fixed_cves", "list[string]", required=False),
        StructuredOutputField("endor_patch", "string", required=False),
        StructuredOutputField("score_explanation", "string", required=False),
    ),
    "vulnerability-explainer": (
        StructuredOutputField("action", "enum"),
        StructuredOutputField("severity", "string"),
        StructuredOutputField("exploitability", "list[string]"),
        StructuredOutputField("remediation", "list[string]"),
        StructuredOutputField("summary", "string"),
        StructuredOutputField("evidence_queries", "list[object]"),
        StructuredOutputField("data_gaps", "list[string]"),
    ),
}

STRUCTURED_OUTPUT_CONTRACTS: dict[str, tuple[StructuredOutputField, ...]] = {
    agent_id: fields + POLICY_OUTPUT_FIELDS
    for agent_id, fields in _BASE_STRUCTURED_OUTPUT_CONTRACTS.items()
}


def known_structured_agent_ids() -> tuple[str, ...]:
    """Return agent ids with structured output contracts."""

    return tuple(sorted(STRUCTURED_OUTPUT_CONTRACTS))


def required_fields_for(
    agent_id: str,
    output_fields: tuple[str, ...] | None = None,
) -> tuple[str, ...]:
    """Return required top-level output fields for an agent."""

    return tuple(field.name for field in _contract_for_output_fields(agent_id, output_fields) if field.required)


def json_schema_for_agent(
    agent_id: str,
    output_fields: tuple[str, ...] | None = None,
    *,
    profile_id: str | None = None,
) -> dict[str, Any]:
    """Return a JSON Schema for the agent's final structured output."""

    contract = _contract_for_output_fields(agent_id, output_fields)
    if not contract:
        raise ValueError(f"unknown structured output contract: {agent_id}")
    properties = {
        field.name: _json_schema_for_field(
            field,
            agent_id=agent_id,
            profile_id=profile_id,
        )
        for field in contract
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": f"Endor Agent Kit {agent_id} final output",
        "type": "object",
        "additionalProperties": False,
        "required": [field.name for field in contract if field.required],
        "properties": properties,
    }


def strict_transport_schema_for_agent(
    agent_id: str,
    output_fields: tuple[str, ...] | None = None,
    *,
    profile_id: str | None = None,
) -> dict[str, Any]:
    """Return a strict-host schema with every logical property present.

    Optional logical fields remain nullable, and
    :func:`normalize_structured_output_payload` converts present-null values
    back to omission before logical validation.
    """

    schema = json_schema_for_agent(
        agent_id,
        output_fields,
        profile_id=profile_id,
    )
    schema["required"] = list(schema["properties"])
    return schema


def validate_structured_output_payload(
    agent_id: str,
    payload: dict[str, Any],
    output_fields: tuple[str, ...] | None = None,
) -> list[str]:
    """Validate top-level field presence and basic JSON value shapes."""

    contract = _contract_for_output_fields(agent_id, output_fields)
    if not contract:
        return []
    payload = normalize_structured_output_payload(
        agent_id,
        payload,
        preserve_null_fields=output_fields or (),
    )
    errors: list[str] = []
    for field in contract:
        if field.name not in payload:
            if field.required:
                errors.append(f"{field.name}: required")
            continue
        errors.extend(_kind_errors(field, payload[field.name]))
        enum_values = ENUM_FIELD_VALUES.get((agent_id, field.name))
        if (
            enum_values is not None
            and isinstance(payload[field.name], str)
            and payload[field.name] not in enum_values
        ):
            errors.append(
                f"{field.name}: must be one of {', '.join(enum_values)}"
            )
    errors.extend(_evidence_query_ledger_errors(payload))
    errors.extend(_evidence_gap_contract_errors(contract, payload))
    errors.extend(_anchor_contract_errors(payload))
    errors.extend(_request_plan_errors(payload))
    errors.extend(_session_header_errors(payload))
    errors.extend(_outbound_call_errors(payload))
    return errors


FRAMING_HEADERS = frozenset({"content-length", "transfer-encoding"})


def _json_type_name(value: Any) -> str:
    """Name a value the way the agent wrote it, which is JSON, not Python.

    A refusal that says `dict` asks the agent to map our runtime onto the
    document it emitted. It writes JSON, so the message names JSON types.
    """

    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, (int, float)):
        return "number"
    return type(value).__name__



def _plan_shape_errors(plan: dict[str, Any], where: str) -> list[str]:
    """Refuse a field the loader does not read, at the level it was written.

    The generated JSON Schema marks every plan object ``additionalProperties:
    false``, but nothing in this module applies that schema to a payload:
    ``validate_structured_output_payload`` checks top-level value shapes and
    then runs the hand-written rules below. Whether the schema is enforced is
    the host runtime's business, and it varies by vendor. So a misplaced field
    was being published to the loader, which refuses the whole plan.

    That is not hypothetical. ``content_type`` written inside each request
    rather than once at the top is the one misplacement that has actually been
    observed, and it costs the entire plan rather than the one field. The
    member names come from the schema so the two cannot drift apart.
    """

    def _members(schema: dict[str, Any]) -> set[str]:
        for variant in schema.get("anyOf", [schema]):
            if isinstance(variant, dict) and "properties" in variant:
                return set(variant["properties"])
        return set()

    plan_schema = _request_plan_schema()
    allowed = _members(plan_schema)
    if not allowed:
        return []

    # Naming the field is not enough on its own: the agent that wrote an
    # unread key has no way to tell which key it should have written, so the
    # refusal carries the member list the loader does read.
    errors = [
        f"{where}: {name} is not a field of the plan, which carries only "
        + ", ".join(sorted(allowed))
        for name in sorted(set(plan) - allowed)
    ]

    for variant in plan_schema.get("anyOf", [plan_schema]):
        if isinstance(variant, dict) and "properties" in variant:
            properties = variant["properties"]
            break
    else:  # pragma: no cover - a plan schema always carries properties
        return errors

    for side in ("baseline", "attack"):
        request = plan.get(side)
        if not isinstance(request, dict):
            continue
        request_allowed = _members(properties[side])
        for name in sorted(set(request) - request_allowed):
            if name in allowed:
                hint = " -- it belongs at the top level of the plan"
            else:
                hint = ", which carries only " + ", ".join(sorted(request_allowed))
                if name.lower() == "headers":
                    hint += (
                        "; name the header the route's gate reads in "
                        "auth_state.session_headers, and the user attaches it"
                    )
            errors.append(f"{where}: {side}.{name} is not a request field{hint}")
    return errors


def _request_plan_errors(payload: dict[str, Any]) -> list[str]:
    """Enforce the loader rules a JSON Schema cannot express.

    The agent writes this document and something else consumes it, so a plan
    that is merely well-shaped is worth nothing: the loader refuses it and the
    run produces no attempt. These are the refusals that survive schema
    validation -- a control pair that is not a pair, an empty derivation note,
    framing headers that stop the two requests being comparable, and routes
    that place the pair on no one endpoint.
    """

    routes = payload.get("route_derivations")
    if not isinstance(routes, list):
        return []

    errors: list[str] = []
    for route in routes:
        if not isinstance(route, dict):
            continue
        plan = route.get("request_plan")
        if not isinstance(plan, dict):
            continue
        where = f"route_derivations: finding {route.get('finding_uuid')} request_plan"

        errors.extend(_plan_shape_errors(plan, where))

        pair = []
        bodies: list[str] = []
        for side in ("baseline", "attack"):
            request = plan.get(side)
            if not isinstance(request, dict):
                errors.append(f"{where}: {side} is required")
                continue
            pair.append((side, request))
            for field in ("method", "path"):
                value = request.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{where}: {side}.{field} must be non-empty")
            body = request.get("body")
            if body is not None and not isinstance(body, str):
                # The loader sends `body` as the bytes it holds, so a plan
                # that writes the payload itself names no bytes and is
                # refused whole. Counted as a body all the same: the type
                # rule and the `content_type` rules below are about
                # different defects, and reporting a correct `content_type`
                # as typing nothing would have the agent move the one field
                # it wrote correctly.
                errors.append(
                    f"{where}: {side}.body must be a JSON string holding the "
                    f"bytes to send, not a JSON {_json_type_name(body)}; "
                    "serialize the payload into a string and declare its "
                    "type in the plan's top-level content_type"
                )
                bodies.append(side)
            # Not `strip()`: a whitespace-only body is still bytes on the
            # wire, sent with whatever type the plan declares or none.
            elif isinstance(body, str) and body != "":
                bodies.append(side)
        content_type = plan.get("content_type")
        typed = isinstance(content_type, str) and content_type.strip()
        if bodies and not typed:
            # Stricter than the loader on purpose. endorctl accepts a body
            # with no content type and sends it untyped; a handler that
            # parses nothing then answers both requests alike, and the
            # attempt records a difference caused by the client rather than
            # by the application. The loader will let an agent make that
            # mistake. A finding whose content type cannot be read from
            # source is an honest data gap, not a plan worth sending.
            errors.append(
                f"{where}: {' and '.join(bodies)} carries a body with no "
                "content_type, so it would be sent untyped and may not be "
                "parsed as intended; set content_type, or record the finding "
                "as a gap"
            )
        if typed and not bodies:
            # The loader refuses this outright, so emitting it costs the
            # whole plan rather than the one field.
            errors.append(
                f"{where}: content_type is set with no body on either "
                "request, which the loader refuses"
            )

        if len(pair) == 2:
            methods = {request.get("method") for _, request in pair}
            if len(methods) > 1:
                errors.append(
                    f"{where}: baseline and attack must share the same method to "
                    "be a control pair; got " + ", ".join(sorted(str(m) for m in methods))
                )

        note = plan.get("baseline_derivation")
        if not isinstance(note, str) or not note.strip():
            errors.append(
                f"{where}: baseline_derivation must say how the baseline was "
                "derived from the attack; the loader refuses an empty one"
            )

        errors.extend(_entry_points_errors(plan, where))

    return errors


# Narrower than the HTTP token grammar on purpose. A dotted token, `$TOKEN`,
# `<name>`, `{{name}}` and `Name: value` are all shapes a credential or a
# template takes, and no header an application authenticates on needs them.
_HEADER_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
_CITATION_FIELDS = frozenset({"file", "line", "source_sha", "excerpt"})


def _cites_a_line(site: Any) -> bool:
    if not isinstance(site, dict):
        return False
    file, line = site.get("file"), site.get("line")
    return (
        isinstance(file, str)
        and bool(file.strip())
        and isinstance(line, int)
        and not isinstance(line, bool)
        and line >= 1
    )


def _session_header_errors(payload: dict[str, Any]) -> list[str]:
    """Hold a session header to a cited name, with no member for a value.

    The name pattern refuses the shapes a template or a dotted token takes. A
    credential made only of letters, digits, `-` and `_` still fits it, so the
    prompt carries the rule against writing one.

    No refusal here quotes what it refused: the likeliest wrong entry is a
    credential, and the message is printed.
    """

    routes = payload.get("route_derivations")
    if not isinstance(routes, list):
        return []

    errors: list[str] = []
    for route in routes:
        auth_state = route.get("auth_state") if isinstance(route, dict) else None
        headers = (
            auth_state.get("session_headers") if isinstance(auth_state, dict) else None
        )
        if headers is None:
            continue
        where = (
            f"route_derivations: finding {route.get('finding_uuid')} "
            "auth_state.session_headers"
        )
        if not isinstance(headers, list):
            errors.append(
                f"{where} must be a list of headers, each with a name and a "
                f"read_site, not a JSON {_json_type_name(headers)}"
            )
            continue
        for index, header in enumerate(headers):
            entry = f"{where}[{index}]"
            if not isinstance(header, dict):
                errors.append(
                    f"{entry} must be an object with a name and a read_site, "
                    f"not a JSON {_json_type_name(header)}"
                )
                continue
            if set(header) - {"name", "read_site"}:
                errors.append(
                    f"{entry} carries only name and read_site; a header value "
                    "never belongs in this output"
                )
            name = header.get("name")
            if not isinstance(name, str) or not _HEADER_NAME_RE.fullmatch(name):
                errors.append(
                    f"{entry}.name must be a bare header name such as Cookie, "
                    "with no value, placeholder or template"
                )
            site = header.get("read_site")
            if isinstance(site, dict) and set(site) - _CITATION_FIELDS:
                errors.append(
                    f"{entry}.read_site carries only "
                    + ", ".join(sorted(_CITATION_FIELDS))
                )
            if not _cites_a_line(site):
                errors.append(
                    f"{entry}.read_site must cite the file and line that reads "
                    "the header or selects the scheme that does; leave out a "
                    "header the source does not support"
                )
    return errors


_OUTBOUND_CALL_STATES = ("found", "none_found", "unknown")


# A webhook's URL is often its credential, so a destination stops at the host.
_PAST_A_HOST = re.compile(
    r"//|\\/|\S@\S|\?[^\s=]*="
    r"|(?<![\w./-])[\w-]+(?:\.[\w-]+)+(?::\d+)?/\S"
)
_AUTHORITY = re.compile(r"[\w.*:${}\[\]-]+/?")
_CALL_CITATION_FIELDS = frozenset(("file", "line", "source_sha"))


def _is_a_host_or_a_setting(destination: str) -> bool:
    _, scheme, rest = destination.strip().partition("://")
    if scheme:
        return _AUTHORITY.fullmatch(rest) is not None
    return _PAST_A_HOST.search(destination) is None


def _carries_another_key(value: dict[str, Any], allowed: frozenset[str]) -> bool:
    return any(key not in allowed and value[key] is not None for key in value)


def _outbound_call_errors(payload: dict[str, Any]) -> list[str]:
    """Refuse a plan that is silent about calls that leave the target.

    A reader takes a missing field for "no side effect", which is a claim the
    agent never made. So a plan states what the reading found, and a reading
    that found nothing says how far it went.
    """

    routes = payload.get("route_derivations")
    if not isinstance(routes, list):
        return []

    errors: list[str] = []
    for route in routes:
        if not isinstance(route, dict):
            continue
        where = f"route_derivations: finding {route.get('finding_uuid')} outbound_calls"
        outbound = route.get("outbound_calls")
        if outbound is None:
            if isinstance(route.get("request_plan"), dict):
                errors.append(
                    f"{where} is required beside a request_plan: state the calls "
                    "that leave the target, or that you found none, or that you "
                    "could not tell"
                )
            continue
        if not isinstance(outbound, dict):
            errors.append(
                f"{where} must be an object with a state, calls and a reading, "
                f"not a JSON {_json_type_name(outbound)}"
            )
            continue
        # No refusal here quotes what it refused: a key can be a URL too.
        if _carries_another_key(outbound, frozenset(("state", "calls", "reading"))):
            errors.append(f"{where} takes only state, calls and reading")

        state = outbound.get("state")
        if state not in _OUTBOUND_CALL_STATES:
            errors.append(
                f"{where}.state must be one of " + ", ".join(_OUTBOUND_CALL_STATES)
            )
            continue
        reading = outbound.get("reading")
        if not isinstance(reading, str) or not reading.strip():
            errors.append(
                f"{where}.reading must say how far the success path was followed"
            )
        elif "://" in reading:
            errors.append(
                f"{where}.reading names files, never a URL: a URL can carry a "
                "credential"
            )

        calls = outbound.get("calls")
        if calls is None:
            calls = []
        if not isinstance(calls, list):
            errors.append(
                f"{where}.calls must be a list, not a JSON {_json_type_name(calls)}"
            )
            continue
        if state == "found" and not calls:
            errors.append(f"{where}: state is found and calls names none")
        if state != "found" and calls:
            errors.append(f"{where}: calls names one and state is {state}, not found")
        for index, call in enumerate(calls):
            entry = f"{where}.calls[{index}]"
            if not isinstance(call, dict):
                errors.append(
                    f"{entry} must be an object with a destination and a "
                    f"citation, not a JSON {_json_type_name(call)}"
                )
                continue
            if _carries_another_key(call, frozenset(("destination", "citation"))):
                errors.append(f"{entry} takes only destination and citation")
            destination = call.get("destination")
            if not isinstance(destination, str) or not destination.strip():
                errors.append(
                    f"{entry}.destination must name the host, or the setting "
                    "that holds it"
                )
            elif not _is_a_host_or_a_setting(destination):
                errors.append(
                    f"{entry}.destination must be a host or a setting name alone, "
                    "with no path, query or file: a full URL can carry a credential"
                )
            citation = call.get("citation")
            if not _cites_a_line(citation):
                errors.append(
                    f"{entry}.citation must cite the file and line that makes "
                    "the call"
                )
            elif _carries_another_key(citation, _CALL_CITATION_FIELDS):
                errors.append(
                    f"{entry}.citation takes only file, line and source_sha: the "
                    "cited line can hold a credential, so it is never quoted"
                )
    return errors


def _path_segments(raw: str) -> list[str]:
    """The segments the loader compares, with dot segments already resolved.

    The client resolves them before sending, so `/files/../admin` is matched
    as the `/admin` that reaches the application.
    """

    path = raw.split("?", 1)[0].split("#", 1)[0].strip()
    return [seg for seg in posixpath.normpath("/" + path).split("/") if seg]


def _is_path_variable(segment: str) -> bool:
    return (
        (segment.startswith("{") and segment.endswith("}"))
        or (segment.startswith("<") and segment.endswith(">"))
        or segment.startswith(":")
        or segment in ("*", "**")
    )


def _route_serves(route: dict[str, str], method: str, path: str) -> bool:
    """Whether one supplied route serves one request, as the loader reads it."""

    if route["method"].strip().upper() != method.strip().upper():
        return False
    segments = _path_segments(route["path"])
    # A trailing wildcard matches a prefix rather than one endpoint, and the
    # loader drops a supplied route that does.
    if segments and (
        segments[-1] in ("*", "**")
        or (segments[-1].startswith("{*") and segments[-1].endswith("}"))
    ):
        return False
    request = _path_segments(path)
    return len(segments) == len(request) and all(
        _is_path_variable(want) or want.lower() == got.lower()
        for want, got in zip(segments, request)
    )


def _entry_points_errors(plan: dict[str, Any], where: str) -> list[str]:
    """Refuse a pair that no supplied route places on one endpoint.

    When the scan resolved no route the supplied ones decide, so a pair whose
    paths differ and that carries none is never attempted. The route is
    required whatever the scan resolved: the loader ignores it when it has a
    better one, so writing it costs nothing.

    A route wider than the one the source registers is NOT caught here.
    `/api/{resource}` serves `/api/health` and `/api/admin`, and nothing in
    the plan separates it from a legitimate `/files/{name}`. The loader
    refuses to guess at that and so does this; the prompt carries the rule.
    """

    entries = plan.get("entry_points")
    if entries is None:
        entries = []
    if not isinstance(entries, list):
        return [
            f"{where}: entry_points must be a list of routes, each with a "
            f"method and a path, not a JSON {_json_type_name(entries)}"
        ]

    errors: list[str] = []
    for index, entry in enumerate(entries):
        name = f"entry_points[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: {name} must be an object with a method and a path")
            continue
        for key in sorted(set(entry) - {"method", "path"}):
            errors.append(
                f"{where}: {name}.{key} is not a field of a route, which "
                "carries only method, path"
            )
        blank = [
            field
            for field in ("method", "path")
            if not isinstance(entry.get(field), str) or not entry[field].strip()
        ]
        errors.extend(f"{where}: {name}.{field} must be non-empty" for field in blank)
        if "path" in blank:
            continue
        segments = _path_segments(entry["path"])
        if segments and all(_is_path_variable(seg) for seg in segments):
            errors.append(
                f"{where}: entry_points route {entry['path']} is made only of path "
                "variables, so it names no endpoint and is refused"
            )
    if errors:
        return errors

    baseline, attack = plan.get("baseline"), plan.get("attack")
    for request in (baseline, attack):
        if not isinstance(request, dict) or not all(
            isinstance(request.get(field), str) and request[field].strip()
            for field in ("method", "path")
        ):
            return []

    if not entries:
        if _path_segments(baseline["path"]) == _path_segments(attack["path"]):
            return []
        return [
            f"{where}: baseline and attack address different paths and the plan "
            "carries no entry_points route, so nothing places them on one "
            "endpoint when the scan resolved none; supply the registered route "
            "that serves both, or write no plan if there is none"
        ]
    if any(
        _route_serves(entry, attack["method"], baseline["path"])
        and _route_serves(entry, attack["method"], attack["path"])
        for entry in entries
    ):
        return []
    return [
        f"{where}: no single entry_points route serves both baseline and attack, "
        "so they are not one endpoint; supply the registered route that serves "
        "both, naming every segment and the method the requests use, or write "
        "no plan if there is none"
    ]


def _anchor_contract_errors(payload: dict[str, Any]) -> list[str]:
    """A finding whose cited code is gone may not carry a derived route.

    Instructing the agent to stop is not the same as the output being unable
    to express having carried on. Anything derived from a file whose cited
    construct is absent describes code that is not there, and a route is the
    part a reader would act on.
    """

    findings = payload.get("findings_under_validation")
    routes = payload.get("route_derivations")
    if not isinstance(findings, list) or not isinstance(routes, list):
        return []

    errors = []
    failed = set()
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        anchor = finding.get("anchor")
        if not isinstance(anchor, dict):
            continue
        if anchor.get("state") == "anchor_failed":
            failed.add(finding.get("finding_uuid"))

        passes_run = anchor.get("passes_run")
        agreement = anchor.get("agreement")
        if isinstance(passes_run, int) and isinstance(agreement, int):
            if agreement < passes_run and not anchor.get("disagreements"):
                errors.append(
                    f"findings_under_validation: finding "
                    f"{finding.get('finding_uuid')} reports anchor agreement "
                    f"{agreement} of {passes_run} but records no "
                    "disagreement; a split anchor must name every candidate "
                    "state it saw rather than carry one pass forward silently"
                )

    if not failed:
        return errors

    for route in routes:
        if not isinstance(route, dict):
            continue
        if route.get("finding_uuid") in failed and route.get("resolved") is True:
            errors.append(
                f"route_derivations: finding {route.get('finding_uuid')} has "
                "anchor.state anchor_failed, so no route may be derived from it"
            )
    return errors


def _contract_for_output_fields(
    agent_id: str,
    output_fields: tuple[str, ...] | None,
) -> tuple[StructuredOutputField, ...]:
    contract = STRUCTURED_OUTPUT_CONTRACTS.get(agent_id, ())
    if output_fields is None:
        return contract
    fields_by_name = {field.name: field for field in contract}
    unknown = tuple(name for name in output_fields if name not in fields_by_name)
    if unknown:
        raise ValueError(f"profile output contract references unknown fields: {', '.join(unknown)}")
    return tuple(
        StructuredOutputField(name, fields_by_name[name].kind, required=True)
        for name in output_fields
    )


def normalize_structured_output_payload(
    agent_id: str,
    payload: dict[str, Any],
    *,
    preserve_null_fields: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Normalize strict present-null optional keys to legacy omitted-key form."""

    normalized = dict(payload)
    preserved = set(preserve_null_fields)
    for field in STRUCTURED_OUTPUT_CONTRACTS.get(agent_id, ()):
        if (
            not field.required
            and field.name not in preserved
            and normalized.get(field.name) is None
        ):
            normalized.pop(field.name, None)
    if agent_id == "ai-sast-remediation" and isinstance(normalized.get("patches"), list):
        normalized["patches"] = [
            _normalize_ai_sast_patch(item) if isinstance(item, dict) else item
            for item in normalized["patches"]
        ]
    return normalized


def _normalize_ai_sast_patch(patch: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(patch)
    aliases = {
        "branch_name": ("branch", "proposed_branch"),
        "changed_files": ("modified_files", "files"),
        "patch_confidence": ("confidence",),
        "patch_reason": ("patch_summary", "reason"),
        "exploit_reproduction_used": ("exploit_context",),
    }
    for canonical, candidates in aliases.items():
        if normalized.get(canonical) is not None:
            continue
        for alias in candidates:
            if normalized.get(alias) is not None:
                normalized[canonical] = normalized[alias]
                break
    return normalized


def _json_schema_for_field(
    field: StructuredOutputField,
    *,
    agent_id: str,
    profile_id: str | None,
) -> dict[str, Any]:
    nullable = not field.required or field.kind == "object"
    profile_override = PROFILE_FIELD_SCHEMA_OVERRIDES.get(
        (agent_id, profile_id, field.name)
    )
    if profile_override is not None:
        return _with_nullable(profile_override(), nullable=nullable)
    if field.name in FIELD_SCHEMA_OVERRIDES:
        return _with_nullable(FIELD_SCHEMA_OVERRIDES[field.name](), nullable=nullable)
    enum_values = ENUM_FIELD_VALUES.get((agent_id, field.name))
    if enum_values is not None:
        return _with_nullable(
            {"type": "string", "enum": list(enum_values)},
            nullable=nullable,
        )
    return _json_schema_for_kind(field.kind, nullable=nullable)


def _json_schema_for_kind(kind: str, *, nullable: bool = False) -> dict[str, Any]:
    if kind.startswith("list["):
        item_kind = kind.removeprefix("list[").removesuffix("]")
        schema: dict[str, Any] = {
            "type": "array",
            "items": _json_schema_for_array_item_kind(item_kind),
        }
        return _with_nullable(schema, nullable=nullable)
    if kind == "object":
        return _with_nullable(_generic_object_schema(), nullable=nullable)
    if kind == "integer":
        return _with_nullable({"type": "integer"}, nullable=nullable)
    if kind in {"string", "enum"}:
        return _with_nullable({"type": "string"}, nullable=nullable)
    return {}


def _json_schema_for_array_item_kind(kind: str) -> dict[str, Any]:
    if kind == "object":
        return _generic_object_schema()
    if kind in {"string", "enum"}:
        return {"type": "string"}
    if kind == "integer":
        return {"type": "integer"}
    return {}


def _with_nullable(schema: dict[str, Any], *, nullable: bool) -> dict[str, Any]:
    if not nullable:
        return schema
    result = dict(schema)
    schema_type = result.get("type")
    if isinstance(schema_type, str):
        result["type"] = [schema_type, "null"]
    enum_values = result.get("enum")
    if isinstance(enum_values, list) and None not in enum_values:
        result["enum"] = [*enum_values, None]
    return result


def _strict_object_schema(properties: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(properties),
        "properties": properties,
    }


def _nullable_string() -> dict[str, Any]:
    return {"type": ["string", "null"]}


def _nullable_integer() -> dict[str, Any]:
    return {"type": ["integer", "null"]}


def _nullable_boolean() -> dict[str, Any]:
    return {"type": ["boolean", "null"]}


def _nullable_enum(values: tuple[str, ...]) -> dict[str, Any]:
    return {"type": ["string", "null"], "enum": [*values, None]}


def _required_string() -> dict[str, Any]:
    return {"type": "string", "minLength": 1}


def _nullable_object() -> dict[str, Any]:
    return _with_nullable(_generic_object_schema(), nullable=True)


def _nullable_endor_project_object() -> dict[str, Any]:
    return _with_nullable(
        _strict_object_schema(
            {
                "matched": _nullable_boolean(),
                "project_uuid": _nullable_string(),
                "project_name": _nullable_string(),
                "namespace": _nullable_string(),
                "match_method": _nullable_string(),
            }
        ),
        nullable=True,
    )


def _nullable_string_array() -> dict[str, Any]:
    return {
        "type": ["array", "null"],
        "items": {"type": "string"},
    }


def _nullable_object_array() -> dict[str, Any]:
    return {
        "type": ["array", "null"],
        "items": _generic_object_schema(),
    }


def _generic_object_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "id": _nullable_string(),
            "uuid": _nullable_string(),
            "name": _nullable_string(),
            "title": _nullable_string(),
            "status": _nullable_string(),
            "summary": _nullable_string(),
            "description": _nullable_string(),
            "source": _nullable_string(),
            "reason": _nullable_string(),
            "url": _nullable_string(),
            "resource": _nullable_string(),
            "resource_type": _nullable_string(),
            "action": _nullable_string(),
            "owner": _nullable_string(),
            "expected_effect": _nullable_string(),
            "validation": _nullable_string(),
            "confirmation_required": _nullable_boolean(),
            "count": _nullable_integer(),
            "result_count": _nullable_integer(),
            "project_uuid": _nullable_string(),
            "endor_project_uuid": _nullable_string(),
            "namespace": _nullable_string(),
            "endor_namespace": _nullable_string(),
            "namespace_provenance": _nullable_string(),
            "repo_full_name": _nullable_string(),
            "repository": _nullable_string(),
            "normalized_repo_full_name": _nullable_string(),
            "repo_url": _nullable_string(),
            "default_branch": _nullable_string(),
            "github_default_branch": _nullable_string(),
            "selected_branch": _nullable_string(),
            "monitored_branch": _nullable_string(),
            "endor_monitored_branch": _nullable_string(),
            "package": _nullable_string(),
            "package_name": _nullable_string(),
            "ecosystem": _nullable_string(),
            "version": _nullable_string(),
            "from_version": _nullable_string(),
            "to_version": _nullable_string(),
            "finding_uuid": _nullable_string(),
            "version_upgrade_uuid": _nullable_string(),
            "uia_uuid": _nullable_string(),
            "severity": _nullable_string(),
            "level": _nullable_string(),
            "risk": _nullable_string(),
            "upgrade_risk": _nullable_string(),
            "cia_status": _nullable_string(),
            "findings_fixed": _nullable_integer(),
            "findings_introduced": _nullable_integer(),
            "path": _nullable_string(),
            "file": _nullable_string(),
            "changed_file": _nullable_string(),
            "changed_files": _nullable_string_array(),
            "files_changed": _nullable_string_array(),
            "modified_files": _nullable_string_array(),
            "line": _nullable_integer(),
            "branch_name": _nullable_string(),
            "proposed_branch": _nullable_string(),
            "base_branch": _nullable_string(),
            "notes": _nullable_string_array(),
            "data_gaps": _nullable_string_array(),
            "evidence": _nullable_string_array(),
            "next_steps": _nullable_string_array(),
            "endor_project": _nullable_endor_project_object(),
            "aliases": _nullable_string_array(),
            "affected_versions": _nullable_string_array(),
            "version_range": _nullable_string(),
            "confidence": _nullable_string(),
            "malware_name": _nullable_string(),
            "campaign": _nullable_string(),
            "indicator": _nullable_string(),
            "type": _nullable_string(),
            "project_name": _nullable_string(),
            "manifest_path": _nullable_string(),
            "observed_version": _nullable_string(),
            "exposure_status": _nullable_string(),
            "match_type": _nullable_string(),
            "first_observed": _nullable_string(),
            "last_observed": _nullable_string(),
            "installed_at": _nullable_string(),
            "detected_at": _nullable_string(),
            "reference": _nullable_string(),
            "references": _nullable_string_array(),
            "iocs": _nullable_string_array(),
            "remediation": _nullable_string_array(),
            "mode": _nullable_string(),
            "project_scope": _nullable_string_array(),
            "ecosystems": _nullable_string_array(),
            "traverse_attempted": _nullable_boolean(),
            "include_child_namespaces": _nullable_boolean(),
            "confirmed_exposure_count": _nullable_integer(),
            "possible_exposure_count": _nullable_integer(),
            "not_observed_count": _nullable_integer(),
            "unknown_due_to_scope_gap_count": _nullable_integer(),
        }
    )


def _project_resolution_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "project_uuid": _nullable_string(),
            "namespace": _nullable_string(),
            "endor_namespace": _nullable_string(),
            "namespace_provenance": _nullable_string(),
            "repo_full_name": _nullable_string(),
            "repo_url": _nullable_string(),
            "normalized_repo_full_name": _nullable_string(),
            "default_branch": _nullable_string(),
            "selected_branch": _nullable_string(),
            "monitored_branch": _nullable_string(),
            "branch_provenance": _nullable_string(),
            "traverse_attempted": _nullable_boolean(),
            "traverse_result": _nullable_string(),
            "attempted_selectors": _nullable_string_array(),
        }
    )


def _execution_context_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "mode": _nullable_enum(("evidence_only", "local_checkout")),
            "endor_auth": _nullable_enum(("available", "unavailable", "unknown")),
            "local_checkout": _nullable_boolean(),
            "source_provider_access": _nullable_enum(
                ("read_write", "read_only", "unavailable", "unknown")
            ),
            "local_validation": _nullable_enum(
                ("available", "unavailable", "not_attempted", "unknown")
            ),
            "limitations": _nullable_string_array(),
        }
    )


def _report_scope_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "project_uuid": _nullable_string(),
            "namespace": _nullable_string(),
            "endor_namespace": _nullable_string(),
            "namespace_provenance": _nullable_string(),
            "repo_full_name": _nullable_string(),
            "repo_url": _nullable_string(),
            "normalized_repo_full_name": _nullable_string(),
            "default_branch": _nullable_string(),
            "selected_branch": _nullable_string(),
            "monitored_branch": _nullable_string(),
            "branch_provenance": _nullable_string(),
            "traverse_attempted": _nullable_boolean(),
            "traverse_result": _nullable_string(),
            "attempted_selectors": _nullable_string_array(),
            "github_org": _nullable_string(),
            "repositories_requested": _nullable_string_array(),
            "mode": _nullable_string(),
            "monitored_branch_policy": _nullable_string(),
            "sampling_mode": _nullable_string(),
            "sample_size": _nullable_integer(),
            "sample_seed": _nullable_string(),
            "sampling_basis": _nullable_string(),
            "coverage_limitations": _nullable_string_array(),
            "v1_exclusions": _nullable_string_array(),
        }
    )


def _findings_browse_applied_filters_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "namespace": _nullable_string(),
            "namespace_provenance": _nullable_string(),
            "namespace_traversal": _nullable_string(),
            "scope": _nullable_string(),
            "project_uuid": _nullable_string(),
            "repository": _nullable_string(),
            "finding_categories": _nullable_string_array(),
            "severity_levels": _nullable_string_array(),
            "status_filter": _nullable_string(),
            "package_name": _nullable_string(),
            "ecosystem": _nullable_string(),
            "dependency_scope": _nullable_string(),
            "reachability_filter": _nullable_string(),
            "cve_or_ghsa": _nullable_string(),
            "tag_filter": _nullable_string(),
            "page_size": _nullable_integer(),
            "completeness_required": _nullable_boolean(),
        }
    )


def _findings_browse_severity_summary_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "count": _nullable_integer(),
            "critical": _nullable_integer(),
            "high": _nullable_integer(),
            "medium": _nullable_integer(),
            "low": _nullable_integer(),
            "info": _nullable_integer(),
            "status": _nullable_string(),
            "summary": _nullable_string(),
        }
    )


def _findings_browse_results_schema() -> dict[str, Any]:
    row = _strict_object_schema(
        {
            "uuid": _nullable_string(),
            "finding_uuid": _nullable_string(),
            "name": _nullable_string(),
            "title": _nullable_string(),
            "level": _nullable_string(),
            "severity": _nullable_string(),
            "project_uuid": _nullable_string(),
            "categories": _nullable_string_array(),
            "finding_categories": _nullable_string_array(),
            "finding_tags": _nullable_string_array(),
            "target_dependency_package_name": _nullable_string(),
            "package_name": _nullable_string(),
            "ecosystem": _nullable_string(),
            "version": _nullable_string(),
            "aliases": _nullable_string_array(),
            "summary": _nullable_string(),
        }
    )
    return {"type": "array", "items": row}


def _findings_browse_pagination_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "page_size": _nullable_integer(),
            "result_count": _nullable_integer(),
            "returned_count": _nullable_integer(),
            "has_next_page": _nullable_boolean(),
            "next_page_token": _nullable_string(),
            "next_page_id": _nullable_string(),
            "status": _nullable_string(),
            "summary": _nullable_string(),
            "complete": _nullable_boolean(),
        }
    )


def _executive_summary_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "issue_title": _nullable_string(),
            "impact": _nullable_string(),
            "likely_owner": _nullable_string(),
            "confidence": _nullable_string(),
            "next_best_action": _nullable_string(),
            "confirmation_required": _nullable_boolean(),
        }
    )


def _intake_classification_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "issue_lanes": _nullable_string_array(),
            "affected_product_area": _nullable_string(),
            "affected_ecosystem": _nullable_string(),
            "affected_integration_type": _nullable_string(),
            "resource_selectors_used": _nullable_string_array(),
        }
    )


def _support_escalation_packet_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "include": _nullable_string_array(),
            "redactions_applied": _nullable_string_array(),
            "reason_to_escalate": _nullable_string(),
        }
    )


def _executive_report_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "verdict": _nullable_string(),
            "headline": _nullable_string(),
            "top_counts": _nullable_object(),
            "top_blockers": _nullable_string_array(),
            "top_actions": _nullable_object_array(),
            "drill_down_sections": _nullable_string_array(),
        }
    )


def _coverage_summary_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "github_repositories_in_scope": _nullable_integer(),
            "github_repositories_sampled": _nullable_integer(),
            "endor_projects_matched": _nullable_integer(),
            "repositories_not_onboarded": _nullable_integer(),
            "repositories_with_dependency_resolution_gaps": _nullable_integer(),
            "repositories_with_reachability_gaps": _nullable_integer(),
            "repositories_with_github_app_gaps": _nullable_integer(),
            "repositories_healthy": _nullable_integer(),
            "repositories_ambiguous": _nullable_integer(),
            "excluded_repositories": _nullable_integer(),
            "top_repeated_blockers": _nullable_string_array(),
        }
    )


def _github_inventory_summary_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "source": _nullable_string(),
            "pagination_complete": _nullable_boolean(),
            "inventory_limit": _nullable_integer(),
            "archived_count": _nullable_integer(),
            "inactive_count": _nullable_integer(),
            "manifest_families_seen": _nullable_string_array(),
            "data_gaps": _nullable_string_array(),
        }
    )


def _github_app_coverage_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "selected_repo_count": _nullable_integer(),
            "selected_project_uuids": _nullable_string_array(),
            "selected_repositories": _nullable_string_array(),
            "repositories_not_selected": _nullable_string_array(),
            "selection_mapping_gaps": _nullable_string_array(),
            "scanner_status": _nullable_string(),
            "sync_errors": _nullable_string_array(),
            "evidence": _nullable_object_array(),
        }
    )


def _selected_remediation_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "package": _nullable_string(),
            "from_version": _nullable_string(),
            "to_version": _nullable_string(),
            "branch_name": _nullable_string(),
            "project_uuid": _nullable_string(),
            "namespace": _nullable_string(),
            "namespace_provenance": _nullable_string(),
            "uia_uuid": _nullable_string(),
            "version_upgrade_uuid": _nullable_string(),
            "upgrade_risk": _nullable_string(),
            "risk": _nullable_string(),
            "cia_status": _nullable_string(),
            "cia": _nullable_string(),
            "findings_fixed": _nullable_integer(),
            "finding_instances_fixed": _nullable_integer(),
            "unique_advisories_fixed": _nullable_integer(),
            "fixed_finding_uuids": _nullable_string_array(),
            "findings_introduced": _nullable_integer(),
            "manifests": _nullable_string_array(),
            "affected_manifests": _nullable_string_array(),
            "selection_blocked": _nullable_boolean(),
        }
    )


def _risk_decision_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "summary": _nullable_string(),
            "reason": _nullable_string(),
            "source_usage_summary": _nullable_string(),
            "validation_requirements": _nullable_string_array(),
        }
    )


def _dependency_graph_audit_schema() -> dict[str, Any]:
    # Derived from the audit engine's own vocabulary so the transport schema
    # and the runtime validator can never drift apart. Imported lazily: this
    # module stays a leaf at import time, and schema builders only run inside
    # json_schema_for_agent(), after package initialization. Frozenset-backed
    # vocabularies are sorted so generated contract JSON stays deterministic.
    from endor_agent_kit.workflow_output_contracts.sca.package_managers import (
        AUDIT_STATUSES,
        CLASSIFICATIONS,
        GRAPH_RUNTIME_KINDS,
        MAVEN_PROFILE,
        MAX_DEPENDENCY_PATH,
        MAX_EVIDENCE_ITEMS,
        MAX_MANIPULATIONS,
        MAX_VALIDATION_REQUIREMENTS,
        SEMANTIC_EFFECTS,
        SUPPORTED_PROFILES,
    )

    # `type` carries only the type-driven (Maven) vocabulary; every
    # mechanism-driven manager keeps `type` null and expresses its construct
    # through the free-string `mechanism`, whose per-manager enforcement is
    # owned by the runtime validator — strict transport schemas cannot
    # express per-manager conditionals.
    maven_types = sorted(
        MAVEN_PROFILE.native_types
        | MAVEN_PROFILE.override_types
        | MAVEN_PROFILE.removal_types
    )
    manipulation = _strict_object_schema(
        {
            "type": _nullable_enum(tuple(maven_types)),
            "coordinate": _nullable_string(),
            "classification": _nullable_enum(CLASSIFICATIONS),
            "semantic_effect": _nullable_enum(SEMANTIC_EFFECTS),
            "mechanism": _nullable_string(),
            "replacement": _nullable_string(),
            "evidence": {
                "type": ["array", "null"],
                "items": {"type": "string"},
                "maxItems": MAX_EVIDENCE_ITEMS,
            },
        }
    )
    return _strict_object_schema(
        {
            "package_manager": _nullable_enum(
                tuple(profile.name for profile in SUPPORTED_PROFILES)
            ),
            "status": _nullable_enum(AUDIT_STATUSES),
            "manifest": _nullable_string(),
            "dependency_path": {
                "type": ["array", "null"],
                "items": {"type": "string"},
                "maxItems": MAX_DEPENDENCY_PATH,
            },
            "manipulations": {
                "type": ["array", "null"],
                "items": manipulation,
                "maxItems": MAX_MANIPULATIONS,
            },
            "validation_requirements": {
                "type": ["array", "null"],
                "items": {"type": "string", "enum": sorted(GRAPH_RUNTIME_KINDS)},
                "maxItems": MAX_VALIDATION_REQUIREMENTS,
            },
        }
    )


def _call_citation_schema() -> dict[str, Any]:
    """A citation with no excerpt: the cited line can hold a webhook's URL."""

    return _with_nullable(
        _strict_object_schema(
            {
                "file": _nullable_string(),
                "line": _nullable_integer(),
                "source_sha": _nullable_string(),
            }
        ),
        nullable=True,
    )


def _source_citation_schema() -> dict[str, Any]:
    """A citation into the validated application's own source."""

    return _with_nullable(
        _strict_object_schema(
            {
                "file": _nullable_string(),
                "line": _nullable_integer(),
                "source_sha": _nullable_string(),
                "excerpt": _nullable_string(),
            }
        ),
        nullable=True,
    )


def _findings_under_validation_schema() -> dict[str, Any]:
    """Findings in scope, and whether this workflow selected each one.

    ``selected`` is recorded per finding because a finding this workflow did
    not select is out of scope, not cleared: this workflow only applies
    where the effect can show up in an HTTP response, and conflating the two
    would turn a scope limit into a safety claim.

    ``anchor`` is a field rather than a sentence in ``data_gaps`` because a
    stale answer does not look stale. A run reporting on code that no longer
    exists still produces a populated, plausible route citation, and the
    verdict does not discriminate either, so with the state only in free text
    the difference between a trustworthy answer and one about deleted code is
    something a reader has to notice. ``basis`` can say ``content`` alone: the
    anchor is the cited construct being present in the file, which needs
    nothing from the environment. A commit corroborates that when one happens
    to be available and is never required, because the agent cannot reliably
    obtain the working tree's commit -- it has no action that returns one, and
    may not shell out for it.
    """

    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "finding_uuid": _nullable_string(),
                "title": _nullable_string(),
                "severity": _nullable_string(),
                "weakness_class": _nullable_string(),
                "sink_file": _nullable_string(),
                "sink_line": _nullable_integer(),
                "sink_type": _nullable_string(),
                "scanned_context_hash": _nullable_string(),
                "source_sha": _nullable_string(),
                "selected": _nullable_boolean(),
                "selection_reason": _nullable_string(),
                "anchor": _with_nullable(_anchor_schema(), nullable=True),
            }
        ),
    }


def _http_request_schema() -> dict[str, Any]:
    """One request of a control pair, in the shape the validator's loader takes.

    No headers. A strict host schema cannot carry a free-form map, and the
    named-property alternative requires every header present, so an unset one
    is emitted as null -- which the loader decodes to an empty string and
    refuses, because a header sent empty is dropped by one client and defaulted
    by another, and the evidence would record a header that was never sent as
    written. Measured against the loader: a null-valued header is refused, and
    both an absent `headers` and a whole-object null are accepted. So the agent
    emits none and the plan carries `"headers": null`, which is a shape known
    to be accepted rather than one inferred to be.
    """

    return _with_nullable(
        _strict_object_schema(
            {
                "method": _nullable_string(),
                "path": _nullable_string(),
                "body": _nullable_string(),
            }
        ),
        nullable=True,
    )


def _request_plan_schema() -> dict[str, Any]:
    """An agent-written request pair, replacing the finding's stored reproduction.

    The loader refuses unknown fields, so every member here is one it accepts
    and nothing else may be added. Shape lives here rather than in the prompt
    because a schema refuses a malformed plan where prose only asks for a
    well-formed one, and because the prompt has no room to describe a dozen
    rules it cannot enforce.
    """

    return _with_nullable(
        _strict_object_schema(
            {
                "baseline": _http_request_schema(),
                "attack": _http_request_schema(),
                "baseline_derivation": _nullable_string(),
                # One top-level field setting the Content-Type of both
                # requests, not a member of either. Measured against the
                # loader: top-level is accepted, and the same key inside a
                # request object is a hard refusal of the whole plan.
                "content_type": _nullable_string(),
                "entry_points": {
                    "type": ["array", "null"],
                    "items": _strict_object_schema(
                        {
                            "method": _nullable_string(),
                            "path": _nullable_string(),
                        }
                    ),
                },
            }
        ),
        nullable=True,
    )


def _anchor_schema() -> dict[str, Any]:
    """Whether the cited code is still there, and what that rests on.

    ``passes_run``, ``agreement`` and ``disagreements`` mirror the route
    derivation's fields for the same reason: the anchor decides whether a
    route is derived at all, so a split anchor that reports one pass's state
    silently buys the whole downstream answer on a disagreement the reader
    never sees.
    """

    return _strict_object_schema(
        {
            "state": _nullable_enum(("anchored", "drifted", "anchor_failed")),
            "cited": _source_citation_schema(),
            "observed": _source_citation_schema(),
            "construct": _nullable_string(),
            "basis": _nullable_enum(("content", "content_and_commit")),
            "passes_run": _nullable_integer(),
            "agreement": _nullable_integer(),
            "disagreements": {
                "type": ["array", "null"],
                "items": _strict_object_schema(
                    {
                        "state": _nullable_enum(
                            ("anchored", "drifted", "anchor_failed")
                        ),
                        "citation": _source_citation_schema(),
                        "carried_forward": _nullable_boolean(),
                        "reason": _nullable_string(),
                    }
                ),
            },
            "commit": _with_nullable(
                _strict_object_schema(
                    {
                        "scanned": _nullable_string(),
                        "working_tree": _nullable_string(),
                        "working_tree_source": _nullable_string(),
                        "matched": _nullable_boolean(),
                    }
                ),
                nullable=True,
            ),
            "reason": _nullable_string(),
        }
    )


def _route_derivations_schema() -> dict[str, Any]:
    """Derived route and inputs, each cited, with cross-pass agreement.

    ``agreement`` and ``passes_run`` are what let a reader tell a stable
    derivation from a lucky one, and ``disagreements`` is why a conflict
    between passes cannot be dropped on the way to the report.

    ``auth_state.state`` is ``gate_found``, not ``guarded``. The agent read a
    line of source; it did not observe the check run on the path under test.
    ``guarded`` asserts a property of the route, which is a claim the reading
    does not support, and a field that can express that claim gets filled in
    with it. ``reading`` carries what the cited line does in the code's own
    terms, so the reader can judge the locus instead of trusting the label.

    ``auth_state.session_headers`` names the headers the gate reads, so the
    user knows which session to attach. It has no member for a value: the
    credential belongs to the user and never enters the agent's output.

    ``outbound_calls`` sits beside ``request_plan`` and not inside it, because
    the loader refuses a plan with a key it does not read. Its negative state is
    ``none_found``, not ``none``: the agent read part of one path, and a field
    that can say no call exists gets filled in with that.

    ``normalized_path`` exists because cross-pass agreement is the reader's
    confidence signal and it was computed on raw strings, so ``{id}`` and
    ``:id`` split a unanimous answer. Normalization canonicalizes parameter
    placeholder syntax only: merging routes that differ in any other way would
    manufacture a false unanimity, which is worse than the under-reporting it
    fixes. ``path`` keeps the route as the application writes it.

    ``prefix`` is separate from ``path`` because an application-wide prefix is
    declared in the server bootstrap, not at the route registration, so it is
    the part of the path a sink-outward read misses. Splitting it out makes the
    omission visible: ``state`` says whether the prefix was found, checked and
    absent, or never established, which a bare path cannot distinguish.
    """

    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "finding_uuid": _nullable_string(),
                "method": _nullable_string(),
                "path": _nullable_string(),
                "normalized_path": _nullable_string(),
                "prefix": _with_nullable(
                    _strict_object_schema(
                        {
                            "state": _nullable_enum(("found", "none", "unknown")),
                            "value": _nullable_string(),
                            "citation": _source_citation_schema(),
                        }
                    ),
                    nullable=True,
                ),
                "route_citation": _source_citation_schema(),
                "auth_state": _with_nullable(
                    _strict_object_schema(
                        {
                            "state": _nullable_enum(
                                ("gate_found", "no_gate_found", "unknown")
                            ),
                            "gate_kind": _nullable_string(),
                            "reading": _nullable_string(),
                            "citation": _source_citation_schema(),
                            "session_headers": {
                                "type": ["array", "null"],
                                "items": _strict_object_schema(
                                    {
                                        "name": _nullable_string(),
                                        "read_site": _source_citation_schema(),
                                    }
                                ),
                            },
                        }
                    ),
                    nullable=True,
                ),
                "request_inputs": {
                    "type": ["array", "null"],
                    "items": _strict_object_schema(
                        {
                            "name": _nullable_string(),
                            "location": _nullable_enum(
                                ("query", "body", "path", "header", "cookie", "unknown")
                            ),
                            "read_site": _source_citation_schema(),
                        }
                    ),
                },
                "passes_run": _nullable_integer(),
                "agreement": _nullable_integer(),
                "disagreements": {
                    "type": ["array", "null"],
                    "items": _strict_object_schema(
                        {
                            "candidate": _nullable_string(),
                            "citation": _source_citation_schema(),
                            "carried_forward": _nullable_boolean(),
                            "reason": _nullable_string(),
                        }
                    ),
                },
                "request_plan": _request_plan_schema(),
                "outbound_calls": _with_nullable(
                    _strict_object_schema(
                        {
                            "state": _nullable_enum(_OUTBOUND_CALL_STATES),
                            "calls": {
                                "type": ["array", "null"],
                                "items": _strict_object_schema(
                                    {
                                        "destination": _nullable_string(),
                                        "citation": _call_citation_schema(),
                                    }
                                ),
                            },
                            "reading": _nullable_string(),
                        }
                    ),
                    nullable=True,
                ),
                "entry_points": _with_nullable(
                    _strict_object_schema(
                        {
                            "state": _nullable_enum(("absent", "agrees", "differs")),
                            "stored_method": _nullable_string(),
                            "stored_path": _nullable_string(),
                            "stored_normalized_path": _nullable_string(),
                        }
                    ),
                    nullable=True,
                ),
                "resolved": _nullable_boolean(),
                "unresolved_reason": _nullable_string(),
            }
        ),
    }


def _decision_procedures_schema() -> dict[str, Any]:
    """The six decision-procedure fields, in order, each cited to source.

    The order is the reading order a human needs to act on the procedure, so
    it is pinned here rather than left to prose. ``outcomes`` splits present
    from absent because an absent observation is an absent observation: it is
    never a statement that the finding is false, and a single free-text field
    makes that collapse easy to write by accident.
    """

    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "finding_uuid": _nullable_string(),
                "precondition": _strict_object_schema(
                    {
                        "statement": _nullable_string(),
                        "holds_in_this_deployment": _nullable_enum(
                            ("yes", "no", "unknown")
                        ),
                        "citation": _source_citation_schema(),
                    }
                ),
                "send": _strict_object_schema(
                    {
                        "request": _nullable_string(),
                        "writes_state": _nullable_boolean(),
                        "write_warning": _nullable_string(),
                        "citation": _source_citation_schema(),
                    }
                ),
                "response_is_decisive": _strict_object_schema(
                    {
                        "decisive": _nullable_boolean(),
                        "reason": _nullable_string(),
                        "citation": _source_citation_schema(),
                    }
                ),
                "observation": _strict_object_schema(
                    {
                        "where_to_look": _nullable_string(),
                        "run_where": _nullable_string(),
                        "commands": _nullable_string_array(),
                        "match_value": _nullable_string(),
                        "present_looks_like": _nullable_string(),
                        "absent_looks_like": _nullable_string(),
                        "citation": _source_citation_schema(),
                    }
                ),
                "outcomes": _strict_object_schema(
                    {
                        "if_present": _nullable_string(),
                        "if_absent": _nullable_string(),
                        "citation": _source_citation_schema(),
                    }
                ),
                "fix_locus": _strict_object_schema(
                    {
                        "change": _nullable_string(),
                        "citation": _source_citation_schema(),
                    }
                ),
                "uncited_fields": _nullable_string_array(),
            }
        ),
    }


def _authorization_scope_schema() -> dict[str, Any]:
    """What was authorized, and the boundary every result is scoped to."""

    return _with_nullable(
        _strict_object_schema(
            {
                "target_origin": _nullable_string(),
                "environment_label": _nullable_string(),
                "user_authorized": _nullable_boolean(),
                "attempts_wrote_state": _nullable_boolean(),
                "scope_statement": _nullable_string(),
            }
        ),
        nullable=True,
    )


def _evidence_queries_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "name": _nullable_string(),
                "resource": _nullable_string(),
                "source": {
                    "type": ["string", "null"],
                    "enum": [*EVIDENCE_QUERY_SOURCE_VALUES, None],
                },
                "status": _nullable_string(),
                "query_template_id": _nullable_string(),
                "filter_summary": _nullable_string(),
                "field_mask_summary": _nullable_string(),
                "result_count": _nullable_integer(),
                "reason": _nullable_string(),
            }
        ),
    }


def _uia_evidence_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "resource": _nullable_string(),
                "resource_type": _nullable_string(),
                "uuid": _nullable_string(),
                "uia_uuid": _nullable_string(),
                "version_upgrade_uuid": _nullable_string(),
                "upgrade_risk": _nullable_string(),
                "cia_status": _nullable_string(),
                "findings_fixed": _nullable_integer(),
                "total_findings_fixed": _nullable_integer(),
                "finding_instances_fixed": _nullable_integer(),
                "unique_advisories_fixed": _nullable_integer(),
                "fixed_finding_uuids": _nullable_string_array(),
                "findings_introduced": _nullable_integer(),
                "total_findings_introduced": _nullable_integer(),
                "fixed_findings": _nullable_string_array(),
                "sample_fixed_findings": _nullable_string_array(),
                "score_explanation": _nullable_string(),
                "breaking_changes": _nullable_string_array(),
            }
        ),
    }


def _ai_sast_evidence_verdicts_schema() -> dict[str, Any]:
    evidence_item = _strict_object_schema(
        {
            "label": _nullable_string(),
            "location": _nullable_string(),
            "url": _nullable_string(),
            "snippet": _nullable_string(),
            "note": _nullable_string(),
        }
    )
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "finding_uuid": _nullable_string(),
                "finding_name": _nullable_string(),
                "classification": _nullable_string(),
                "severity": _nullable_string(),
                "cwe": _nullable_string(),
                "source_location": _nullable_string(),
                "file_path": _nullable_string(),
                "source_sha": _nullable_string(),
                "source_ref": _nullable_string(),
                "source_ref_provenance": _nullable_string(),
                "sast_rule_id": _nullable_string(),
                "data_flow_summary": _nullable_string(),
                "scorecard_summary": _nullable_string(),
                "exploit_reproduction_summary": _nullable_string(),
                "remediation_guidance_summary": _nullable_string(),
                "priority_rationale": _nullable_string(),
                "result_count": _nullable_integer(),
                "evidence": {"type": ["array", "null"], "items": evidence_item},
            }
        ),
    }


def _remediation_candidates_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "package": _nullable_string(),
                "from_version": _nullable_string(),
                "to_version": _nullable_string(),
                "uia_uuid": _nullable_string(),
                "version_upgrade_uuid": _nullable_string(),
                "upgrade_risk": _nullable_string(),
                "cia_status": _nullable_string(),
                "findings_fixed": _nullable_integer(),
                "findings_introduced": _nullable_integer(),
                "reason": _nullable_string(),
            }
        ),
    }


def _patch_plan_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "package": _nullable_string(),
                "from_version": _nullable_string(),
                "to_version": _nullable_string(),
                "manifest": _nullable_string(),
                "branch_name": _nullable_string(),
                "change_type": _nullable_string(),
                "status": _nullable_string(),
                "reason": _nullable_string(),
            }
        ),
    }


def _validation_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "command": _nullable_string(),
                "status": _nullable_string(),
                "reason": _nullable_string(),
                "output": _nullable_string(),
            }
        ),
    }


def _patch_validation_plan_schema() -> dict[str, Any]:
    return {
        "type": ["array", "null"],
        "items": _strict_object_schema(
            {
                "command": _nullable_string(),
                "status": _nullable_string(),
                "purpose": _nullable_string(),
            }
        ),
    }


def _change_impact_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "patch_digest": {
                "type": ["string", "null"],
                "pattern": "^[0-9a-f]{64}$",
            },
            "status": {
                "type": ["string", "null"],
                "enum": ["verified", "blocked", "unavailable", "not_applicable", None],
            },
            "searched_call_sites": _nullable_string_array(),
            "factories": _nullable_string_array(),
            "tests": _nullable_string_array(),
            "framework_providers": _nullable_string_array(),
            "config_keys": _nullable_string_array(),
            "validation_evidence": _nullable_string_array(),
        }
    )


def _patches_schema() -> dict[str, Any]:
    nullable_strings = (
        "finding_uuid",
        "source_sha",
        "patch_diff",
        "patch_reason",
        "patch_summary",
        "reason",
        "remediation_guidance_used",
        "remediation_guidance_rejected",
        "exploit_reproduction_used",
        "exploit_context",
        "file_path",
        "branch_name",
        "branch",
        "proposed_branch",
    )
    nullable_arrays = (
        "changed_files",
        "modified_files",
        "files",
        "sibling_files_referenced",
    )
    properties = {name: _nullable_string() for name in nullable_strings}
    properties.update({name: _nullable_integer() for name in ("patch_confidence", "confidence")})
    properties.update({name: _nullable_string_array() for name in nullable_arrays})
    properties["validation_plan"] = _patch_validation_plan_schema()
    properties["change_impact"] = _with_nullable(_change_impact_schema(), nullable=True)
    return {
        "type": "array",
        "items": _strict_object_schema(properties),
    }


def _change_requests_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "status": _nullable_string(),
                "base_branch": _nullable_string(),
                "proposed_branch": _nullable_string(),
                "title": _nullable_string(),
                "body": _nullable_string(),
                "url": _nullable_string(),
                "reason": _nullable_string(),
                "inventory": _with_nullable(_change_request_inventory_schema(), nullable=True),
            }
        ),
    }


def _change_request_inventory_schema() -> dict[str, Any]:
    candidate = _strict_object_schema(
        {
            "author": _nullable_string(),
            "author_type": _nullable_string(),
            "branch": _nullable_string(),
            "state": _nullable_string(),
            "files": _nullable_string_array(),
            "url": _nullable_string(),
            "current_version": _nullable_string(),
            "target_version": _nullable_string(),
            "exact_duplicate": _nullable_boolean(),
        }
    )
    key = _strict_object_schema(
        {
            "repository": _nullable_string(),
            "base_branch": _nullable_string(),
            "ecosystem": _nullable_string(),
            "normalized_package": _nullable_string(),
            "manifest": _nullable_string(),
            "current_version": _nullable_string(),
            "target_version": _nullable_string(),
            "finding_set": _nullable_string_array(),
        }
    )
    reconciliation = _strict_object_schema(
        {
            "status": _nullable_string(),
            "reason": _nullable_string(),
            "selected_target_version": _nullable_string(),
            "uia_evidence_checked_at": _nullable_string(),
            "upstream_evidence_checked_at": _nullable_string(),
            "operator_choice_required": _nullable_boolean(),
        }
    )
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "lookup_method": _nullable_string(),
            "checked_at": _nullable_string(),
            "fresh_recheck": _nullable_boolean(),
            "key": _with_nullable(key, nullable=True),
            "candidates": {"type": ["array", "null"], "items": candidate},
            "reconciliation": _with_nullable(reconciliation, nullable=True),
        }
    )


def _selection_plan_change_requests_schema() -> dict[str, Any]:
    """Require one semantically complete inventory at the SCA selection gate."""

    candidate = _strict_object_schema(
        {
            "author": _required_string(),
            "author_type": _required_string(),
            "branch": _required_string(),
            "state": _required_string(),
            "files": {"type": "array", "items": {"type": "string"}},
            "url": _required_string(),
            "current_version": _nullable_string(),
            "target_version": _nullable_string(),
            "exact_duplicate": {"type": "boolean"},
        }
    )
    key = _strict_object_schema(
        {
            "repository": _required_string(),
            "base_branch": _required_string(),
            "ecosystem": _required_string(),
            "normalized_package": _required_string(),
            "manifest": _required_string(),
            "current_version": _required_string(),
            "target_version": _required_string(),
            "finding_set": {"type": "array", "items": {"type": "string"}},
        }
    )
    reconciliation = _strict_object_schema(
        {
            "status": _required_string(),
            "reason": _nullable_string(),
            "selected_target_version": _nullable_string(),
            "uia_evidence_checked_at": _nullable_string(),
            "upstream_evidence_checked_at": _nullable_string(),
            "operator_choice_required": _nullable_boolean(),
        }
    )
    inventory = _strict_object_schema(
        {
            "status": {
                "type": "string",
                "enum": [
                    "none_found",
                    "exact_duplicate",
                    "different_target",
                    "unavailable",
                ],
            },
            "lookup_method": _required_string(),
            "checked_at": _required_string(),
            "fresh_recheck": {"type": "boolean"},
            "key": key,
            "candidates": {"type": "array", "items": candidate},
            "reconciliation": reconciliation,
        }
    )
    request = _strict_object_schema(
        {
            "status": _nullable_string(),
            "base_branch": _nullable_string(),
            "proposed_branch": _nullable_string(),
            "title": _nullable_string(),
            "body": _nullable_string(),
            "url": _nullable_string(),
            "reason": _nullable_string(),
            "inventory": inventory,
        }
    )
    return {
        "type": "array",
        "minItems": 1,
        "maxItems": 1,
        "items": request,
    }


def _tickets_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "status": _nullable_string(),
                "title": _nullable_string(),
                "body": _nullable_string(),
                "url": _nullable_string(),
                "reason": _nullable_string(),
            }
        ),
    }


def _policy_context_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "status": _nullable_string(),
            "pack_id": _nullable_string(),
            "pack_version": _nullable_string(),
            "sha256": _nullable_string(),
            "source": _nullable_string(),
        }
    )


def _policy_evaluations_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": _strict_object_schema(
            {
                "policy_id": _nullable_string(),
                "effect": _nullable_string(),
                "decision": _nullable_string(),
                "message": _nullable_string(),
                "facts_used": _nullable_string_array(),
                "missing_facts": _nullable_string_array(),
                "invalid_facts": _nullable_string_array(),
            }
        ),
    }


def _task_state_schema() -> dict[str, Any]:
    return _strict_object_schema(
        {
            "schema_version": {"type": "string", "const": "1"},
            "run_id": _nullable_string(),
            "workflow_instance_id": _nullable_string(),
            "workflow_intent_digest": _nullable_string(),
            "phase": _nullable_string(),
            "source_profile": _nullable_string(),
            "target_profile": _nullable_string(),
            "source_phase": _nullable_string(),
            "target_phase": _nullable_string(),
            "parent_state_digest": _nullable_string(),
            "repository": _nullable_string(),
            "namespace": _nullable_string(),
            "head_fingerprint": _nullable_string(),
            "diff_fingerprint": _nullable_string(),
            "status": _nullable_string(),
            "evidence": _nullable_object(),
            "plan": _nullable_object(),
            "validation": _nullable_object_array(),
            "change_request_inventory": _nullable_object_array(),
            "external_action_ids": _nullable_string_array(),
            "data_gaps": _nullable_string_array(),
        }
    )


PROFILE_FIELD_SCHEMA_OVERRIDES = {
    (
        "ai-sast-remediation",
        "evidence-check",
        "verdicts",
    ): _ai_sast_evidence_verdicts_schema,
    (
        "sca-remediation",
        "selection-plan",
        "change_requests",
    ): _selection_plan_change_requests_schema,
    (
        "findings-browser",
        "browse",
        "applied_filters",
    ): _findings_browse_applied_filters_schema,
    (
        "findings-browser",
        "browse",
        "severity_summary",
    ): _findings_browse_severity_summary_schema,
    (
        "findings-browser",
        "browse",
        "finding_results",
    ): _findings_browse_results_schema,
    (
        "findings-browser",
        "browse",
        "pagination",
    ): _findings_browse_pagination_schema,
}


FIELD_SCHEMA_OVERRIDES = {
    "executive_report": _executive_report_schema,
    "executive_summary": _executive_summary_schema,
    "intake_classification": _intake_classification_schema,
    "coverage_summary": _coverage_summary_schema,
    "github_inventory_summary": _github_inventory_summary_schema,
    "github_app_coverage": _github_app_coverage_schema,
    "support_escalation_packet": _support_escalation_packet_schema,
    "project_resolution": _project_resolution_schema,
    "execution_context": _execution_context_schema,
    "report_scope": _report_scope_schema,
    "selected_remediation": _selected_remediation_schema,
    "selected_upgrade": _selected_remediation_schema,
    "dependency_delta": _generic_object_schema,
    "risk_decision": _risk_decision_schema,
    "dependency_graph_audit": _dependency_graph_audit_schema,
    "findings_under_validation": _findings_under_validation_schema,
    "route_derivations": _route_derivations_schema,
    "decision_procedures": _decision_procedures_schema,
    "authorization_scope": _authorization_scope_schema,
    "evidence_queries": _evidence_queries_schema,
    "uia_evidence": _uia_evidence_schema,
    "remediation_candidates": _remediation_candidates_schema,
    "remediation_options": _remediation_candidates_schema,
    "upgrade_candidates": _remediation_candidates_schema,
    "patch_plan": _patch_plan_schema,
    "patches": _patches_schema,
    "validation": _validation_schema,
    "validation_plan": _validation_schema,
    "change_requests": _change_requests_schema,
    "tickets": _tickets_schema,
    "policy_context": _policy_context_schema,
    "policy_evaluations": _policy_evaluations_schema,
    "task_state": _task_state_schema,
}


def _kind_errors(field: StructuredOutputField, value: Any) -> list[str]:
    if field.kind.startswith("list["):
        if not isinstance(value, list):
            return [f"{field.name}: must be an array"]
        return []
    if field.kind == "object":
        if value is not None and not isinstance(value, dict):
            return [f"{field.name}: must be an object or null"]
        return []
    if field.kind == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return [f"{field.name}: must be an integer"]
        return []
    if field.kind in {"string", "enum"}:
        if not isinstance(value, str):
            return [f"{field.name}: must be a string"]
        return []
    return []


def _evidence_gap_contract_errors(
    contract: tuple[StructuredOutputField, ...],
    payload: dict[str, Any],
) -> list[str]:
    required = {field.name for field in contract if field.required}
    if "evidence_queries" not in required:
        return []
    evidence_queries = payload.get("evidence_queries")
    data_gaps = payload.get("data_gaps")
    if isinstance(evidence_queries, list) and isinstance(data_gaps, list):
        if not evidence_queries and not data_gaps:
            return ["data_gaps: required when evidence_queries is empty"]
        if not evidence_queries and _claims_current_evidence(payload):
            return ["evidence_queries: required when current Endor or repository evidence is claimed"]
    return []


EVIDENCE_QUERY_LEDGER_FIELDS = (
    "name",
    "resource",
    "source",
    "status",
    "query_template_id",
    "filter_summary",
    "field_mask_summary",
    "result_count",
    "reason",
)

EVIDENCE_QUERY_REQUIRED_TEXT_FIELDS = ("name", "resource", "source", "status")
EVIDENCE_QUERY_SOURCE_VALUES = (
    "endorctl_agent_api",
    "endor_mcp",
    "local_repository",
    "user_input",
    "public_docs",
)
EVIDENCE_QUERY_GAP_STATUSES = (
    "blocked",
    "error",
    "failed",
    "lookup_unavailable",
    "no_results",
    "unavailable",
)
LARGE_RESULT_ARTIFACT_QUERY_IDS = frozenset(
    {
        "ai-sast-list",
        "finding-browser-complete-counts",
        "tenant-package-inventory",
    }
)
EVIDENCE_QUERY_SUCCESS_STATUSES = frozenset(
    {"completed", "confirmed", "ok", "success", "succeeded"}
)
ARTIFACT_METADATA_RE = re.compile(
    r"artifact_ref=[^;\s]+;sha256=[0-9a-f]{64};"
    r"format=[A-Za-z0-9._+-]+;bytes=[1-9][0-9]*"
)


def _evidence_query_ledger_errors(payload: dict[str, Any]) -> list[str]:
    evidence_queries = payload.get("evidence_queries")
    if not isinstance(evidence_queries, list):
        return []
    data_gaps = _string_list(payload.get("data_gaps"))
    errors: list[str] = []
    for index, item in enumerate(evidence_queries):
        if not isinstance(item, dict):
            errors.append(f"evidence_queries[{index}]: must be an object")
            continue
        has_unsupported_fields = False
        for field in item:
            if field not in EVIDENCE_QUERY_LEDGER_FIELDS:
                has_unsupported_fields = True
                errors.append(f"evidence_queries[{index}].{field}: unsupported ledger field")
        for field in EVIDENCE_QUERY_REQUIRED_TEXT_FIELDS:
            if not _text(item.get(field)):
                suffix = (
                    "required"
                    if has_unsupported_fields and field in {"name", "source"}
                    else "must be a non-empty string"
                )
                errors.append(f"evidence_queries[{index}].{field}: {suffix}")
        source = _text(item.get("source"))
        if source and source not in EVIDENCE_QUERY_SOURCE_VALUES:
            errors.append(
                f"evidence_queries[{index}].source: must be one of "
                f"{', '.join(EVIDENCE_QUERY_SOURCE_VALUES)}"
            )
        for field in EVIDENCE_QUERY_LEDGER_FIELDS:
            if field == "result_count" or field not in item or item[field] is None:
                continue
            if not isinstance(item[field], str):
                errors.append(f"evidence_queries[{index}].{field}: must be a string or null")
        if "result_count" in item and item["result_count"] is not None:
            if isinstance(item["result_count"], bool) or not isinstance(item["result_count"], int):
                errors.append(f"evidence_queries[{index}].result_count: must be an integer or null")
        status = _text(item.get("status")).lower()
        if any(marker in status for marker in EVIDENCE_QUERY_GAP_STATUSES):
            if not _text(item.get("reason")) and not data_gaps:
                errors.append(f"evidence_queries[{index}].reason: required for unavailable or failed evidence")
        query_template_id = _text(item.get("query_template_id"))
        filter_summary = _text(item.get("filter_summary")).lower()
        list_all_delivery = "list-all" in filter_summary and not re.search(
            r"list-all\s*(?:==|=|:)\s*false\b", filter_summary
        )
        if (
            status in EVIDENCE_QUERY_SUCCESS_STATUSES
            and (
                query_template_id in LARGE_RESULT_ARTIFACT_QUERY_IDS
                or list_all_delivery
            )
            and not ARTIFACT_METADATA_RE.search(_text(item.get("reason")))
        ):
            errors.append(
                f"evidence_queries[{index}].reason: successful large-result route "
                "requires artifact_ref, sha256, format, and bytes metadata"
            )
    return errors


def _claims_current_evidence(payload: dict[str, Any]) -> bool:
    for field in (
        "findings",
        "sca_findings",
        "remediation_candidates",
        "remediation_options",
        "uia_evidence",
        "version_upgrades",
        "upgrade_candidates",
        "verdicts",
        "dependencies_reviewed",
        "affected_resources",
    ):
        if isinstance(payload.get(field), list) and payload[field]:
            return True
    for field in ("project_resolution", "report_scope"):
        value = payload.get(field)
        if isinstance(value, dict):
            status = _text(value.get("status")).lower()
            if status == "resolved" and _text(value.get("project_uuid")):
                return True
    return False


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        if isinstance(item, str):
            result.append(item)
        elif isinstance(item, dict):
            text = " ".join(
                str(item.get(field))
                for field in ("id", "signal", "reason", "description")
                if item.get(field)
            )
            if text:
                result.append(text)
    return result


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""
