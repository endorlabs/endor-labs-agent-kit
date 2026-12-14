"""Universal Plugins Directory skills-only package publication."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import unicodedata

from endor_agent_kit.catalog_schema import CatalogPluginPackage
from endor_agent_kit.compilers.codex import HOST as CODEX_HOST, render_codex_skill
from endor_agent_kit.prepared_source_recipe import PreparedSourceRecipe
from endor_agent_kit.publication.plugin_package_common import (
    COMPOSER_ICON_PATH,
    ENDOR_BRAND_GREEN,
    PLUGIN_DISPLAY_NAME,
    PLUGIN_NAME,
    package_version,
    write_composer_icon,
    write_logo,
)
from endor_agent_kit.publication.runtime_support import (
    ARTIFACT_SUMMARIZER_NAME,
    write_artifact_summarizer_file,
)


CODEX_DIRECTORY_CHANNEL = "official-directory"
CODEX_DIRECTORY_PACKAGE_ROOT = Path("plugins") / "codex-directory" / PLUGIN_NAME
CODEX_DIRECTORY_SETUP_SKILL_ID = "endor-agent-kit-setup"
CODEX_DIRECTORY_SKILL_IDS = (
    "ai-sast-remediation",
    "cicd-posture",
    "configuration-automation",
    "dependency-reviewer",
    "findings-browser",
    "malware-responder",
    "oss-upgrade-investigator",
    "remediation-planning",
    "sca-remediation",
    "troubleshooting",
    "vulnerability-explainer",
)
CODEX_DIRECTORY_ALL_SKILL_IDS = tuple(
    sorted((*CODEX_DIRECTORY_SKILL_IDS, CODEX_DIRECTORY_SETUP_SKILL_ID))
)
CODEX_DIRECTORY_SUMMARIZER_COMMAND = (
    'python3 "$SKILL_DIR/scripts/summarize_endor_artifact.py"'
)
CODEX_DIRECTORY_SUMMARIZER_GUIDANCE = (
    "For large-result capture, take the active skill path disclosed by Codex, set "
    "`SKILL_DIR` to the absolute parent directory of this `SKILL.md`, and invoke "
    "the skill-local helper from `$SKILL_DIR/scripts/summarize_endor_artifact.py`; "
    "never resolve it from the current working directory."
)


@dataclass(frozen=True)
class CodexDirectoryPluginPublication:
    """Result of publishing the Universal Plugins Directory package."""

    package_record: CatalogPluginPackage
    written: tuple[Path, ...]


def publish_codex_directory_plugin_package(
    prepared_recipes: tuple[PreparedSourceRecipe, ...] | list[PreparedSourceRecipe],
    destination: Path,
) -> CodexDirectoryPluginPublication | None:
    """Publish the exact canonical skills-only package, preserving it for partial runs."""

    codex_recipes = [
        prepared
        for prepared in prepared_recipes
        if CODEX_HOST in prepared.recipe.compatible_hosts
    ]
    if not codex_recipes:
        return None

    # The official directory ships an exact curated set. An agent outside that
    # set is simply not part of this package: select the curated ids rather
    # than refuse to publish, so adding an agent to the kit cannot break the
    # directory package. Putting a new agent in the directory stays a
    # deliberate edit to CODEX_DIRECTORY_SKILL_IDS.
    codex_recipes = [
        prepared
        for prepared in codex_recipes
        if prepared.recipe.id in CODEX_DIRECTORY_SKILL_IDS
    ]
    recipe_ids = [prepared.recipe.id for prepared in codex_recipes]
    duplicate_ids = sorted({agent_id for agent_id in recipe_ids if recipe_ids.count(agent_id) > 1})
    if duplicate_ids:
        raise ValueError(
            "Codex official-directory publication requires the canonical workflow set ("
            f"duplicate ids: {', '.join(duplicate_ids)})"
        )
    if set(recipe_ids) < set(CODEX_DIRECTORY_SKILL_IDS):
        return None
    missing_ids = sorted(set(CODEX_DIRECTORY_SKILL_IDS) - set(recipe_ids))
    if missing_ids:
        raise ValueError(
            "Codex official-directory publication is missing canonical ids: "
            + ", ".join(missing_ids)
        )

    package_dir = destination / CODEX_DIRECTORY_PACKAGE_ROOT
    if package_dir.exists():
        shutil.rmtree(package_dir)
    (package_dir / ".codex-plugin").mkdir(parents=True)
    (package_dir / "skills").mkdir()
    (package_dir / "assets").mkdir()

    version = package_version()
    sorted_recipes = sorted(codex_recipes, key=lambda prepared: prepared.recipe.id)
    written: list[Path] = []
    for prepared in sorted_recipes:
        skill_dir = package_dir / "skills" / prepared.recipe.id
        (skill_dir / "agents").mkdir(parents=True)
        (skill_dir / "scripts").mkdir()

        skill = skill_dir / "SKILL.md"
        skill.write_text(
            render_codex_skill(
                prepared,
                generated_context="Endor Labs Agent Kit Universal Plugins Directory plugin",
                compact_plugin=True,
                package_name=PLUGIN_NAME,
                package_version=version,
                artifact_summarizer_command=CODEX_DIRECTORY_SUMMARIZER_COMMAND,
                artifact_summarizer_guidance=CODEX_DIRECTORY_SUMMARIZER_GUIDANCE,
                normalized_frontmatter=True,
            ),
            encoding="utf-8",
        )
        written.append(skill)

        openai_yaml = skill_dir / "agents" / "openai.yaml"
        openai_yaml.write_text(_render_openai_yaml(prepared), encoding="utf-8")
        written.append(openai_yaml)

        helper = write_artifact_summarizer_file(
            skill_dir / "scripts" / ARTIFACT_SUMMARIZER_NAME
        )
        written.append(helper)

    setup_dir = package_dir / "skills" / CODEX_DIRECTORY_SETUP_SKILL_ID
    (setup_dir / "agents").mkdir(parents=True)
    setup_skill = setup_dir / "SKILL.md"
    setup_skill.write_text(
        _render_setup_skill(sorted_recipes, version),
        encoding="utf-8",
    )
    written.append(setup_skill)
    setup_metadata = setup_dir / "agents" / "openai.yaml"
    setup_metadata.write_text(_render_setup_openai_yaml(), encoding="utf-8")
    written.append(setup_metadata)

    logo = write_logo(package_dir / "assets")
    written.append(logo)
    composer_icon = write_composer_icon(package_dir / "assets")
    written.append(composer_icon)

    manifest = package_dir / ".codex-plugin" / "plugin.json"
    manifest.write_text(
        json.dumps(_codex_directory_manifest(version), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    written.append(manifest)

    package_record = CatalogPluginPackage.from_published_package(
        destination,
        host=CODEX_HOST,
        name=PLUGIN_NAME,
        display_name=PLUGIN_DISPLAY_NAME,
        version=version,
        package_dir=package_dir,
        included_agents=tuple(prepared.recipe.id for prepared in sorted_recipes),
        distribution_channel=CODEX_DIRECTORY_CHANNEL,
    )
    return CodexDirectoryPluginPublication(
        package_record=package_record,
        written=tuple(written),
    )


def _render_openai_yaml(prepared: PreparedSourceRecipe) -> str:
    recipe = prepared.recipe
    description = _truncate(_single_line(recipe.short_description or recipe.description), 100)
    default_prompt = f"Use ${recipe.id} for this Endor Labs workflow."
    # JSON is a strict YAML subset. Using it here keeps the metadata portable to
    # the stdlib-only immutable-mirror validator while remaining valid openai.yaml.
    return json.dumps(
        {
            "interface": {
                "display_name": recipe.name,
                "short_description": description,
                "default_prompt": default_prompt,
            },
            "policy": {"allow_implicit_invocation": True},
        },
        indent=2,
        sort_keys=True,
    ) + "\n"


def _render_setup_openai_yaml() -> str:
    return json.dumps(
        {
            "interface": {
                "display_name": "Endor Agent Kit Setup",
                "short_description": "Check local Endor Agent Kit readiness",
                "default_prompt": (
                    "Use $endor-agent-kit-setup to check Endor Agent Kit readiness."
                ),
            },
            "policy": {"allow_implicit_invocation": True},
        },
        indent=2,
        sort_keys=True,
    ) + "\n"


def _render_setup_skill(
    prepared_recipes: list[PreparedSourceRecipe],
    version: str,
) -> str:
    workflow_ids = ", ".join(
        f"`{prepared.recipe.id}`" for prepared in prepared_recipes
    )
    description = _single_line(
        "Use when checking Endor Agent Kit readiness in Codex, verifying the "
        "local Endor CLI, authentication, namespace, GitHub, or toolchain prerequisites."
    )
    return "\n".join(
        [
            "---",
            f"name: {CODEX_DIRECTORY_SETUP_SKILL_ID}",
            f"description: {json.dumps(description, ensure_ascii=False)}",
            "---",
            "",
            "<!-- Generated by Endor Labs Agent Kit. Do not hand-edit installed copies. -->",
            (
                "<!-- endor_agent_kit_managed=true "
                f"agent_id={CODEX_DIRECTORY_SETUP_SKILL_ID} host=codex-directory "
                f"package={PLUGIN_NAME} version={version} -->"
            ),
            "",
            "# Endor Agent Kit Setup For Codex",
            "",
            (
                f"This public Codex package contains eleven workflow skills plus "
                f"`{CODEX_DIRECTORY_SETUP_SKILL_ID}`. Plugin installation is already complete; "
                "this package does not bundle a custom-agent installer."
            ),
            "",
            f"Bundled workflows: {workflow_ids}.",
            "",
            "## Authentication Boundary",
            "",
            "- The plugin itself has no hosted MCP server, connector, app, OAuth flow, or bundled credentials.",
            "- Endor workflows use the customer's local `endorctl` process and its existing authentication configuration.",
            "- Let `endorctl` consume authentication internally. Never print, copy, parse, or ask the user to paste secret values.",
            "- Treat missing or expired Endor authentication as a local readiness issue, not a plugin installation failure.",
            "- Normal setup does not require MCP. Discuss or configure MCP only when the user explicitly asks for that separate capability.",
            "",
            _setup_source(prepared_recipes).rstrip(),
            "",
            "## Codex Directory Rules",
            "",
            "- Do not search for or install repository-marketplace custom agents from this public-directory package.",
            "- Start a new Codex task after installing or updating the plugin so all bundled skills are discoverable.",
            "- Setup never runs scans, remediates findings, or edits repositories.",
            "",
        ]
    )


def _setup_source(prepared_recipes: list[PreparedSourceRecipe]) -> str:
    first_path = prepared_recipes[0].path
    candidates = [
        first_path.parents[2] / "plugin-support" / "setup" / "setup.md",
        Path.cwd() / "source" / "plugin-support" / "setup" / "setup.md",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    raise FileNotFoundError("source/plugin-support/setup/setup.md")


def _codex_directory_manifest(version: str) -> dict[str, object]:
    return {
        "name": PLUGIN_NAME,
        "version": version,
        "description": "Endor Labs security workflows and setup for Codex.",
        "author": {
            "name": "Endor Labs",
            "url": "https://www.endorlabs.com/",
        },
        "homepage": "https://github.com/endorlabs/ai-plugins",
        "repository": "https://github.com/endorlabs/ai-plugins",
        "license": "MIT",
        "keywords": ["endor-labs", "security", "sca", "sast", "codex"],
        "skills": "./skills/",
        # Listing presentation matches the live Universal Plugins Directory
        # entry published for 2.2.2, so an uploaded ZIP imports the same
        # metadata the portal already shows instead of regressing it. The
        # portal requires the support, privacy, and terms URLs on import.
        "interface": {
            "displayName": PLUGIN_DISPLAY_NAME,
            "shortDescription": "Endor security workflows",
            "longDescription": (
                "Packaged AppSec workflows for SCA remediation, AI SAST triage, "
                "CI/CD posture, malware response, findings review, Endor Labs "
                "setup, and more."
            ),
            "developerName": "Endor Labs",
            "category": "Security",
            "capabilities": [
                "Security",
                "Remediation",
                "Investigation",
                "Application Security",
                "Agentic Workflows",
                "Agentic Remediation",
                "Agentic AppSec",
            ],
            "websiteURL": "https://www.endorlabs.com/",
            "supportURL": "https://www.endorlabs.com/lp/contact-us",
            "privacyPolicyURL": "https://www.endorlabs.com/legal/privacy-policy",
            "termsOfServiceURL": "https://www.endorlabs.com/legal/terms-of-use",
            "defaultPrompt": [
                "Browse and summarize my active Endor findings.",
                "Investigate an Endor vulnerability and explain its impact.",
                "Plan a safe dependency remediation using Endor evidence.",
            ],
            "brandColor": ENDOR_BRAND_GREEN,
            "composerIcon": f"./{COMPOSER_ICON_PATH}",
            "logo": "./assets/logo.png",
        },
    }


def _single_line(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", value).strip())


def _truncate(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"
