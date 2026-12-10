from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest
import yaml

from endor_agent_kit.cli import main
from endor_agent_kit.compilers import (
    compile_claude_code,
    compile_claude_managed_agents,
    compile_codex,
    compile_gemini,
    compile_raw,
)
from endor_agent_kit.compilers.claude_code import _disallowed_tools
from endor_agent_kit.profile_contracts import compile_profile_contract
from endor_agent_kit.recipe import HostCapabilities, EndorAgentRecipe

from conftest import GeneratedCatalog, repo_root


ENTERPRISE_EDITION_SHA256 = "9b7889f093119d8e9be5dd67483931707d91b10dfc2c54dc253ebe7231500d2b"


def _copy_agent(tmp_path: Path) -> Path:
    src = repo_root() / "source" / "agents" / "dependency-reviewer"
    dst = tmp_path / "dependency-reviewer"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("dist"))
    return dst / "recipe.yaml"


def _minimal_recipe(*, read_files: bool) -> EndorAgentRecipe:
    return EndorAgentRecipe(
        recipe_schema_version=1,
        id="read-only-fixture",
        name="Read Only Fixture",
        version="1.0.0",
        description="Fixture",
        safety_class="read_only",
        supported_transports=("mcp",),
        host_capabilities_required=HostCapabilities(read_files=read_files),
        inputs=(),
        outputs=(),
        evals="evals/cases.yaml",
        compatible_hosts=("claude-code",),
        mutations=(),
        required_endor_mcp_tools=("get_resource",),
        instructions_path="instructions.md",
        model="sonnet",
    )


def test_claude_code_compiler_emits_selected_customer_artifact(tmp_path):
    recipe = _copy_agent(tmp_path)

    outputs = compile_claude_code(recipe)

    assert [path.name for path in outputs] == [
        name
        for _edition in ("developer-edition", "enterprise-edition")
        for name in (
            "dependency-reviewer.md",
            "dependency-reviewer-package-decision.md",
            "dependency-reviewer-package-risk.md",
            "dependency-reviewer-repository-review.md",
        )
    ]
    enterprise = (
        recipe.parent / "dist" / "claude-code" / "enterprise-edition" / "dependency-reviewer.md"
    ).read_text()

    enterprise_header = enterprise.split("---", 2)[1]
    assert "\ntools:" not in enterprise_header
    assert (recipe.parent / "dist" / "claude-code" / "developer-edition").is_dir()
    assert "mcpServers:" in enterprise_header
    assert "endor-cli-tools:" in enterprise_header
    assert "alwaysLoad: true" in enterprise_header
    assert "disallowedTools: Bash" not in enterprise_header
    assert "model: sonnet" in enterprise_header
    assert "endorctl agent api --agent-id dependency-reviewer list" in enterprise
    assert "data_gaps" in enterprise
    assert "## Endor Knowledge Pack" in enterprise
    assert "## Structured Output Contract" in enterprise
    assert enterprise.rfind("## Structured Output Contract") > enterprise.rfind("## Endor Knowledge Pack")
    assert "Before the first tool call, select the smallest task profile" in enterprise
    assert "Context first" in enterprise


def test_claude_code_compiler_emits_named_profile_variants_in_same_edition_bundle(tmp_path):
    source = repo_root() / "source" / "agents" / "sca-remediation"
    target = tmp_path / "sca-remediation"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("dist"))

    outputs = compile_claude_code(target / "recipe.yaml", edition="enterprise-edition")

    assert [path.name for path in outputs] == [
        "sca-remediation.md",
        "sca-remediation-resolve-scope.md",
        "sca-remediation-evidence-check.md",
        "sca-remediation-selection-plan.md",
    ]
    scoped = (target / "dist" / "claude-code" / "enterprise-edition" / "sca-remediation-evidence-check.md").read_text()
    selection = (target / "dist" / "claude-code" / "enterprise-edition" / "sca-remediation-selection-plan.md").read_text()
    base = (target / "dist" / "claude-code" / "enterprise-edition" / "sca-remediation.md").read_text()
    selection_contract = compile_profile_contract("sca-remediation", "selection-plan")
    assert "name: sca-remediation-evidence-check" in scoped
    assert "Profiles: `evidence-check`" in scoped
    assert "`selection-plan` - Selection Plan" not in scoped
    assert len(scoped) < len(base) * 0.7
    assert "Never edit files" in scoped
    assert "Do not fabricate findings" in scoped
    assert "## PR/MR Body And Comment Requirements" not in scoped
    for field in (
        "summary",
        "project_resolution",
        "evidence_queries",
        "selected_remediation",
        "dependency_graph_audit",
    ):
        assert f"`{field}`" in selection
    assert "dependency_graph_audit" in selection_contract.output_fields
    assert '"remediation_candidates": []' not in selection
    assert '"patch_plan": []' not in selection
    assert '"tickets": []' not in selection
    assert "## Task State Resume Contract" not in selection


def test_claude_code_compiler_emits_noncompact_projected_profile_contract(tmp_path):
    source = repo_root() / "source" / "agents" / "findings-browser"
    target = tmp_path / "findings-browser"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("dist"))

    outputs = compile_claude_code(target / "recipe.yaml", edition="enterprise-edition")

    assert [path.name for path in outputs] == [
        "findings-browser.md",
        "findings-browser-browse.md",
    ]
    out_dir = target / "dist" / "claude-code" / "enterprise-edition"
    base = (out_dir / "findings-browser.md").read_text()
    browse = (out_dir / "findings-browser-browse.md").read_text()
    assert "name: findings-browser-browse" in browse
    assert "This task-profile field projection is authoritative" in browse
    assert "omit every other recipe field" in browse
    assert "`recommended_next_steps` (`list[object]`)" in base
    assert "`recommended_next_steps` (`list[object]`)" not in browse


def test_ai_sast_profile_variant_reduces_input_without_losing_safety_invariants(tmp_path):
    source = repo_root() / "source" / "agents" / "ai-sast-remediation"
    target = tmp_path / "ai-sast-remediation"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("dist"))

    compile_claude_code(target / "recipe.yaml", edition="enterprise-edition")

    out_dir = target / "dist" / "claude-code" / "enterprise-edition"
    base = (out_dir / "ai-sast-remediation.md").read_text()
    scoped = (out_dir / "ai-sast-remediation-evidence-check.md").read_text()
    assert len(scoped) < len(base) * 0.7
    assert "Do not execute exploit steps against live systems" in scoped
    assert "Never let the developer requesting an exception self-approve it" in scoped
    assert "Create the Endor exception policy only after verified AppSec approval" not in scoped


@pytest.mark.publication
def test_plugin_package_prompts_stay_within_compact_budgets(
    generated_catalog: GeneratedCatalog,
):
    dest = generated_catalog.root

    errors: list[str] = []
    for path in _plugin_prompt_files(dest):
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(dest).as_posix()
        budget = _prompt_budget(relative)
        if len(text) > budget:
            errors.append(f"{relative}: {len(text)} > {budget}")
        if "endor-agent-kit-setup" not in relative:
            for required in (
                "Evidence Gate Contract",
                "Never use memory",
                "Never dump or `cat` Endor config files",
                "Structured Output Contract",
                "Default response mode is concise human-readable Markdown",
                "Use structured JSON mode only when the user or calling runtime explicitly requests",
            ):
                if required not in text:
                    errors.append(f"{relative}: missing {required!r}")
    assert errors == []


def test_claude_code_disallowed_tools_allow_read_only_file_access():
    disallowed = set(_disallowed_tools(_minimal_recipe(read_files=True)))

    assert not {"Read", "Glob", "Grep", "LS"} & disallowed
    assert {"Write", "Edit", "MultiEdit", "NotebookRead", "NotebookEdit"} <= disallowed
    assert "WebFetch" in disallowed
    assert "TodoWrite" in disallowed


def test_claude_code_disallowed_tools_block_file_access_by_default():
    disallowed = set(_disallowed_tools(_minimal_recipe(read_files=False)))

    assert {"Read", "Glob", "Grep", "LS"} <= disallowed
    assert {"Write", "Edit", "MultiEdit", "NotebookRead", "NotebookEdit"} <= disallowed


def test_claude_code_compiler_edition_filter(tmp_path):
    recipe = _copy_agent(tmp_path)

    outputs = compile_claude_code(recipe, edition="developer-edition")

    assert len(outputs) == 4
    assert {output.parent.name for output in outputs} == {"developer-edition"}
    assert not (recipe.parent / "dist" / "claude-code" / "enterprise-edition").exists()


def test_claude_managed_agents_compiler_emits_selected_customer_artifact(tmp_path):
    recipe = _copy_agent(tmp_path)

    outputs = compile_claude_managed_agents(recipe)

    assert [path.name for path in outputs] == [
        "agent.yaml",
        "environment.yaml",
        "session-template.yaml",
    ]
    enterprise = yaml.safe_load(
        (recipe.parent / "dist" / "claude-managed-agents" / "enterprise-edition" / "agent.yaml").read_text()
    )
    enterprise_environment = yaml.safe_load(
        (
            recipe.parent
            / "dist"
            / "claude-managed-agents"
            / "enterprise-edition"
            / "environment.yaml"
        ).read_text()
    )

    assert not (recipe.parent / "dist" / "claude-managed-agents" / "developer-edition").exists()

    assert enterprise["model"] == "claude-sonnet-4-6"
    assert enterprise["mcp_servers"][0]["type"] == "url"
    assert enterprise["mcp_servers"][0]["name"] == "endor"
    enterprise_tools = {tool["type"]: tool for tool in enterprise["tools"]}
    assert "mcp_toolset" in enterprise_tools
    assert enterprise_tools["agent_toolset_20260401"]["default_config"]["enabled"] is False
    assert enterprise_tools["agent_toolset_20260401"]["configs"] == [
        {
            "name": "bash",
            "enabled": True,
            "permission_policy": {"type": "always_ask"},
        }
    ]
    assert "endorctl agent api --agent-id dependency-reviewer list" in enterprise["system"]
    assert enterprise_environment["name"] == "endor-dependency-reviewer"
    assert enterprise_environment["config"]["packages"] == {"npm": ["endorctl"]}


def test_claude_code_compiler_accepts_legacy_variant_aliases(tmp_path):
    recipe = _copy_agent(tmp_path)

    outputs = compile_claude_code(recipe, variant="standard")

    assert len(outputs) == 4
    assert {output.parent.name for output in outputs} == {"developer-edition"}
    assert not (recipe.parent / "dist" / "claude-code" / "standard").exists()


def test_cli_compiles_named_edition_and_legacy_variant_alias(tmp_path, capsys):
    developer_recipe = _copy_agent(tmp_path / "developer")
    enterprise_recipe = _copy_agent(tmp_path / "enterprise")

    developer_status = main([
        "compile",
        str(developer_recipe),
        "--target",
        "claude-code",
        "--edition",
        "developer-edition",
    ])
    developer_output = capsys.readouterr().out
    enterprise_status = main([
        "compile",
        str(enterprise_recipe),
        "--target",
        "claude-code",
        "--variant",
        "extended",
    ])
    enterprise_output = capsys.readouterr().out

    assert developer_status == 0
    assert enterprise_status == 0
    assert "developer-edition/dependency-reviewer.md" in developer_output
    assert "enterprise-edition/dependency-reviewer.md" in enterprise_output


def test_cli_compiles_claude_managed_agents_target(tmp_path, capsys):
    recipe = _copy_agent(tmp_path)

    status = main([
        "compile",
        str(recipe),
        "--target",
        "claude-managed-agents",
        "--edition",
        "developer-edition",
    ])
    output = capsys.readouterr().out

    assert status == 0
    assert "claude-managed-agents/developer-edition/agent.yaml" in output
    assert "claude-managed-agents/enterprise-edition" not in output


def test_claude_code_compiler_removes_legacy_output_dirs(tmp_path):
    recipe = _copy_agent(tmp_path)
    legacy_standard = recipe.parent / "dist" / "claude-code" / "standard"
    legacy_extended = recipe.parent / "dist" / "claude-code" / "extended"
    legacy_standard.mkdir(parents=True)
    legacy_extended.mkdir(parents=True)
    (legacy_standard / "dependency-reviewer.md").write_text("stale", encoding="utf-8")
    (legacy_extended / "dependency-reviewer.md").write_text("stale", encoding="utf-8")

    compile_claude_code(recipe)

    assert not legacy_standard.exists()
    assert not legacy_extended.exists()
    assert (recipe.parent / "dist" / "claude-code" / "developer-edition").is_dir()
    assert (recipe.parent / "dist" / "claude-code" / "enterprise-edition").is_dir()


def test_claude_code_enterprise_edition_pins_read_only_endorctl_command_shapes(tmp_path):
    recipe = _copy_agent(tmp_path)
    compile_claude_code(recipe, edition="enterprise-edition")

    enterprise = (
        recipe.parent / "dist" / "claude-code" / "enterprise-edition" / "dependency-reviewer.md"
    ).read_text()

    assert _fenced_blocks(enterprise, "bash") == []
    assert "endorctl agent api --agent-id dependency-reviewer list -r PackageVersion" in enterprise
    assert "--field-mask \"uuid,meta.name,spec.ecosystem,spec.package_name,spec.release_timestamp\"" in enterprise
    assert "Shell execution is limited to the documented read-only" in enterprise
    assert "QuerySimilarPackages" not in enterprise


def test_raw_compiler_emits_setup_bundle(tmp_path):
    recipe = _copy_agent(tmp_path)

    outputs = compile_raw(recipe)

    names = {path.name for path in outputs}
    assert names == {
        "system-prompt-developer-edition.md",
        "system-prompt-enterprise-edition.md",
        "mcp-config.json",
        "endorctl-setup.md",
    }
    assert "endor-cli-tools" in (recipe.parent / "dist" / "raw" / "mcp-config.json").read_text()
    assert "read-only Endor lookups" in (recipe.parent / "dist" / "raw" / "endorctl-setup.md").read_text()


def test_remediation_planning_raw_prompt_defaults_to_human_with_explicit_json_mode(tmp_path):
    source = repo_root() / "source" / "agents" / "remediation-planning"
    target = tmp_path / "remediation-planning"
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("dist"))

    compile_raw(target / "recipe.yaml")

    prompt = (
        target / "dist" / "raw" / "system-prompt-enterprise-edition.md"
    ).read_text(encoding="utf-8")
    assert "Return concise prose plus a JSON object" not in prompt
    assert "By default, return concise human-readable Markdown" in prompt
    assert "If the user or calling runtime explicitly" in prompt
    assert "return exactly one bare JSON object" in prompt
    assert "Default response mode is concise human-readable Markdown" in prompt
    assert "non-whitespace character must be `{`" in prompt
    assert "last non-whitespace\ncharacter must be `}`" in prompt
    assert "Do not add a preamble" in prompt
    assert "trailing explanation" in prompt
    assert "Markdown fence" in prompt
    assert "The normal selection path is Project lookup, one ranked VersionUpgrade summary" in prompt
    assert "It is not a three-call ceiling" in prompt
    assert "Every attempted\nEndor call must have exactly one `evidence_queries` row" in prompt
    assert "failed,\nzero-result, retry, and fallback calls" in prompt
    assert "`source: endorctl_agent_api`" in prompt


def test_codex_compiler_emits_skill_artifact(tmp_path):
    recipe = _copy_agent(tmp_path)
    data = recipe.read_text(encoding="utf-8")
    data = data.replace("  - claude-managed-agents\n", "  - claude-managed-agents\n  - codex\n")
    recipe.write_text(data, encoding="utf-8")

    outputs = compile_codex(recipe)

    assert [path.name for path in outputs] == ["SKILL.md"]
    skill = (recipe.parent / "dist" / "codex" / "dependency-reviewer" / "SKILL.md").read_text()
    assert "name: dependency-reviewer" in skill
    assert "Generated from Endor Agent Kit recipe `dependency-reviewer`" in skill
    assert "## Codex Host Contract" in skill
    assert "Shell commands, when used, must stay read-only" in skill
    assert "## Structured Output Contract" in skill
    assert "endorctl agent api --agent-id dependency-reviewer list" in skill


def test_gemini_compiler_emits_skill_and_subagent_artifacts(tmp_path):
    recipe = _copy_agent(tmp_path)
    data = recipe.read_text(encoding="utf-8")
    data = data.replace("  - claude-managed-agents\n", "  - claude-managed-agents\n  - gemini\n")
    data = data.replace(
        "  claude-managed-agents:\n    - enterprise-edition\n",
        "  claude-managed-agents:\n    - enterprise-edition\n  gemini:\n    - enterprise-edition\n",
    )
    recipe.write_text(data, encoding="utf-8")

    outputs = compile_gemini(recipe)

    assert [path.name for path in outputs] == ["SKILL.md", "dependency-reviewer.md"]
    skill = (recipe.parent / "dist" / "gemini" / "dependency-reviewer" / "SKILL.md").read_text()
    agent = (
        recipe.parent / "dist" / "gemini" / "dependency-reviewer" / "dependency-reviewer.md"
    ).read_text()
    agent_frontmatter = yaml.safe_load(agent.split("---", 2)[1])

    assert "name: dependency-reviewer" in skill
    assert "Generated from Endor Agent Kit recipe `dependency-reviewer`" in skill
    assert "## Gemini CLI Host Contract" in skill
    assert "Shell commands, when used, must stay read-only" in skill
    assert "## Structured Output Contract" in skill
    assert "endorctl agent api --agent-id dependency-reviewer list" in skill
    assert "data_gaps" in skill
    assert agent_frontmatter["kind"] == "local"
    assert agent_frontmatter["model"] == "gemini-3.5-flash"
    assert agent_frontmatter["max_turns"] == 30
    assert "mcpServers" not in agent_frontmatter
    assert "endor_agent_kit_managed=true" in agent
    assert "## Gemini CLI Host Contract" in agent


def test_raw_compiler_removes_legacy_prompt_names(tmp_path):
    recipe = _copy_agent(tmp_path)
    raw_dir = recipe.parent / "dist" / "raw"
    raw_dir.mkdir(parents=True)
    legacy_standard = raw_dir / "system-prompt-standard.md"
    legacy_extended = raw_dir / "system-prompt-extended.md"
    legacy_standard.write_text("stale", encoding="utf-8")
    legacy_extended.write_text("stale", encoding="utf-8")

    compile_raw(recipe)

    assert not legacy_standard.exists()
    assert not legacy_extended.exists()
    assert (raw_dir / "system-prompt-developer-edition.md").is_file()
    assert (raw_dir / "system-prompt-enterprise-edition.md").is_file()


def test_claude_code_compiler_golden_hashes(tmp_path):
    recipe = _copy_agent(tmp_path)
    compile_claude_code(recipe)
    enterprise = recipe.parent / "dist" / "claude-code" / "enterprise-edition" / "dependency-reviewer.md"

    assert _sha256(enterprise) == ENTERPRISE_EDITION_SHA256


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fenced_blocks(text: str, language: str) -> list[str]:
    blocks: list[str] = []
    marker = f"```{language}\n"
    for after_marker in text.split(marker)[1:]:
        blocks.append(after_marker.split("```", 1)[0])
    return blocks


def _plugin_prompt_files(root: Path) -> list[Path]:
    patterns = (
        "plugins/claude/endor-labs-agent-kit/agents/*.md",
        "plugins/claude/ai-plugins/agents/*.md",
        "plugins/codex/endor-labs-agent-kit/skills/*/SKILL.md",
        "plugins/codex/endor-labs-agent-kit/bundled-skills/*/SKILL.md",
        "plugins/codex/endor-labs-agent-kit/agents/*.toml",
        "plugins/gemini/endor-labs-agent-kit/skills/*/SKILL.md",
        "plugins/gemini/endor-labs-agent-kit/agents/*.md",
        "plugins/antigravity/endor-labs-agent-kit/skills/*/SKILL.md",
        "plugins/antigravity/endor-labs-agent-kit/agents/*.md",
        "agents/*.md",
        "skills/*/SKILL.md",
        "cursor-sdk/agents/*.md",
    )
    paths: set[Path] = set()
    for pattern in patterns:
        paths.update(root.glob(pattern))
    return sorted(paths)


def _prompt_budget(relative_path: str) -> int:
    agent_id = _agent_id_from_prompt_path(relative_path)
    if agent_id == "create-endor-labs-agent":
        # Authoring support is not a runtime workflow agent. Its schema and
        # provider-generation guidance are intentionally self-contained.
        return 15_000
    if agent_id == "endor-agent-kit-setup":
        return 11_000
    if agent_id == "dependency-reviewer":
        # Preserve the evidence ledger and dual human/structured response modes.
        return 20_050
    if agent_id == "continuous-pentesting":
        # The prompt is mostly safety contract, and none of it compacts well:
        # the rules that keep the agent from sending its own request, from
        # reading an absent observation as a false positive, and from claiming
        # production exploitability are the reason this agent is publishable
        # at all. The six cited decision-procedure fields and the fixed exhibit
        # headings are the deliverable. The application-wide path prefix step
        # is also uncompactable: without it the agent reports the bare
        # registered path, which is the wrong path on any application that
        # sets a global prefix, and the framework markers are what make the
        # step work across frameworks rather than one. Two further rules are
        # also uncompactable: the authorization locus must be reported as a
        # located fact rather than a working control, and cross-pass agreement
        # must be compared on a normalized path, bounded so it never merges
        # two different routes. Both are stated with the reasoning, because a
        # bare prohibition is the kind a model talks itself out of. Largest
        # A fourth rule is equally uncompactable: one registration line is
        # often reachable under several verbs, and naming one of them
        # under-reports the attack surface silently, since that failure only
        # ever misses a route and never invents one. The tier-2 invocation and
        # the opt-in escalation carry their own warnings, the dependency
        # between the escalation and its generated check, and the limit of
        # what redaction removes -- recognised credentials, not every secret.
        # Overstating that last one would have a reader hand on an evidence
        # directory believing it safe to share.
        #
        # The anchor check is the last uncompactable piece: a finding cites a
        # line, the code may have moved, and the rule for deciding whether the
        # cited construct is still present has to state its own basis or a
        # reader cannot tell a live answer from one about deleted code.
        #
        # Putting the anchor under the route's unanimity discipline is what
        # moved the number last: an anchor that disagrees with itself across
        # passes decides whether a route is derived at all, so a schema and a
        # rule that cannot express the disagreement buy the whole downstream
        # answer on a split the reader never sees.
        #
        # Defining API sameness moved it again. "The same dangerous API" read
        # two ways -- the same call target, or the same effect -- and measured
        # 3 of 3 against a stale corpus, the effect reading won: a delete call
        # swapped for a different delete call was classified anchored, with
        # every pass noticing the swap and rationalising it. Unanimity cannot
        # catch that, because the passes agreed; only the rule can.
        #
        # Reading the scan's own entry_points and reporting whether it agrees
        # with the derived route is the last addition. It is a standing
        # measurement -- scanner route accuracy against agent route accuracy,
        # on the customer's code -- and `differs` is a signal nothing else
        # surfaces. The field never replaces the derived route: measured on a
        # pinned application, 2 of 11 resolved routes were ones no scanner
        # frontend can emit, so preferring the stored field would discard them.
        #
        # This is the first raise paid for partly out of compaction rather than
        # entirely out of headroom, which is what the note below asked for. The
        # addition measured +515 characters and a compaction pass gave back
        # 303 of them, cutting justification clauses only: every one of the 65
        # phrases the tests pin to this prompt still appears verbatim, which is
        # the check that makes a compaction pass safe to do at all.
        #
        # Largest generated plugin projection is 34,489 characters (the Codex
        # TOML, whose escaping is the widest); retain it with small headroom.
        # This is the largest prompt in the kit by some margin -- about 14
        # percent above configuration-automation at 30,250 -- and it has grown
        # six times across two sittings, twice in this one. That trend is the
        # thing to watch, not any single raise: both raises here paid for a
        # measured correctness rule, and 222 characters of the 721 they asked
        # for came back out by tightening the new prose and dropping a line
        # the new rule had made redundant. Every section is load-bearing
        # safety contract or a measured correctness rule, so the honest ways
        # down are a compaction pass with its own measurement, or splitting
        # the workflow, never a quiet deletion or an omit marker chosen to
        # dodge this number. The compaction pass this note asked for has now
        # happened once and returned 303 characters; the next one is a
        # restructuring job, not a trim of redundant clauses, and it wants its
        # own change rather than a ride alongside a feature.
        return 34_800
    if agent_id == "oss-upgrade-investigator":
        # Exact compact VersionUpgrade candidate/detail masks add source-level
        # prompt bytes while avoiding much larger unbounded response bodies.
        return 18_450
    if agent_id == "findings-browser":
        # Traversal, completeness, filter, and query-ledger rules are required
        # safety behavior. The largest generated host projection is 15,305
        # characters; retain it with small, agent-specific headroom.
        return 16_600
    if agent_id == "malware-responder":
        # The exact Finding-to-DependencyMetadata route prevents broad tenant
        # inventory reads and incorrect PackageVersion target lookups. The
        # exposure-verdict contract adds bounded customer-facing guidance;
        # retain modest headroom above the largest generated host artifact.
        return 15_400
    if agent_id == "remediation-planning":
        # The selected-package fallback and evidence-ledger contract add useful
        # source-level bytes while keeping the normal route to three reads. The
        # shared exact-project preflight adds a small bounded identity contract.
        return 16_250
    if agent_id == "configuration-automation":
        # Adaptive single-, selected-, and fleet-scope readiness routing adds
        # complete-inventory artifact contracts without per-repository fanout.
        return 30_250
    if agent_id == "troubleshooting":
        # Diagnostic-lane selection and targeted fallback rules are retained
        # because they prevent speculative cross-lane calls.
        return 30_000
    if agent_id == "cicd-posture":
        return 26_000
    if agent_id == "sca-remediation":
        # Full fallback carries resume, duplicate-PR, worktree-isolation, exact
        # evidence-ledger/count, validation-backed risk-decision, and strict
        # selection-plan nested-key contracts. The compact selection-evidence
        # projection, manifest-overlap reconciliation, and source/delivery
        # capability preflight and bounded Maven dependency-path audit are
        # quality-critical. The exact dependency_graph_audit key/enum contract
        # plus the bare-token validation_requirements and selection_blocked
        # no-candidate rules (required so prompt-only hosts emit gate-valid
        # audits), the consolidated audit section covering Maven, Gradle, the
        # npm registry family, the PyPI registry family (pip/Poetry/
        # Pipenv/uv), Go, NuGet, Bundler, and Cargo with the
        # transitive-closure depth rule and per-manager mechanism table,
        # the replay-driven inventory and replacement-format rules plus the
        # selection-plan approved_low_risk ceiling rule, the replay-driven
        # no-UIA counter-derivation and branch `+` normalization rules, the
        # NuGet MSBuild-layering rules, the Bundler unified-resolution and
        # require-false-suppression rules, and the Cargo patch/rename,
        # lockfile-hold, and feature-suppression rules measure 67,884
        # characters on the largest generated host artifact (the codex
        # plugin TOML variant, whose escaping adds to the raw markdown's
        # 67,406); retain bounded headroom. Scoped profiles retain separate
        # <70% checks.
        return 68_350
    if agent_id == "ai-sast-remediation":
        return 36_000
    if agent_id == "vulnerability-explainer":
        return 14_750
    return 13_000


def _agent_id_from_prompt_path(relative_path: str) -> str:
    path = Path(relative_path)
    if path.name == "SKILL.md":
        return path.parent.name
    stem = path.stem
    if stem in {"endor-agent-kit-setup-agent", "endor-agent-kit-setup"}:
        return "endor-agent-kit-setup"
    if stem in {"troubleshooting-agent", "troubleshooting"}:
        return "troubleshooting"
    if stem.startswith("endor-"):
        stem = stem[len("endor-"):]
    if stem.endswith("-agent"):
        stem = stem[: -len("-agent")]
    known_agent_ids = {
        "ai-sast-remediation",
        "cicd-posture",
        "dependency-reviewer",
        "endor-agent-kit-setup",
        "troubleshooting",
        "findings-browser",
        "malware-responder",
        "dependency-reviewer",
        "configuration-automation",
        "remediation-planning",
        "dependency-reviewer",
        "sca-remediation",
        "oss-upgrade-investigator",
        "vulnerability-explainer",
    }
    for agent_id in sorted(known_agent_ids, key=len, reverse=True):
        if stem == agent_id or stem.startswith(f"{agent_id}-"):
            return agent_id
    return stem
