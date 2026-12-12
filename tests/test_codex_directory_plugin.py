from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unicodedata
import zipfile

import pytest
import yaml

from conftest import GeneratedCatalog, repo_root
from endor_agent_kit.catalog_schema import CatalogPluginPackage
from endor_agent_kit.prepared_source_recipe import prepare_source_recipe
from endor_agent_kit.publication.codex_directory_plugin import (
    CODEX_DIRECTORY_ALL_SKILL_IDS,
    CODEX_DIRECTORY_CHANNEL,
    CODEX_DIRECTORY_PACKAGE_ROOT,
    CODEX_DIRECTORY_SETUP_SKILL_ID,
    CODEX_DIRECTORY_SKILL_IDS,
    _codex_directory_manifest,
    publish_codex_directory_plugin_package,
)
from endor_agent_kit.publication.coordinator import HostArtifactPublication
from endor_agent_kit.publication.plugin_package_common import package_version
from endor_agent_kit.publisher import publish_recipes
from scripts.build_codex_directory_submission import build_archive, validate_package


pytestmark = pytest.mark.publication


def _package(root: Path) -> Path:
    return root / CODEX_DIRECTORY_PACKAGE_ROOT


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _normalized_skill_metadata(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).strip().split())


def test_official_directory_skill_metadata_is_pre_normalized(
    generated_catalog: GeneratedCatalog,
):
    skills = _package(generated_catalog.root) / "skills"

    for skill_id in CODEX_DIRECTORY_ALL_SKILL_IDS:
        text = (skills / skill_id / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = yaml.safe_load(text.split("---", 2)[1])

        assert frontmatter["name"] == _normalized_skill_metadata(
            frontmatter["name"]
        ), skill_id
        assert frontmatter["description"] == _normalized_skill_metadata(
            frontmatter["description"]
        ), skill_id


def test_generated_catalog_contains_isolated_skills_only_codex_package(
    generated_catalog: GeneratedCatalog,
):
    package = _package(generated_catalog.root)

    assert {path.name for path in (package / "skills").iterdir()} == set(
        CODEX_DIRECTORY_ALL_SKILL_IDS
    )
    assert {path.name for path in package.iterdir()} == {
        ".codex-plugin",
        "assets",
        "skills",
    }
    assert not (package / "hooks").exists()
    assert not (package / "agents").exists()
    assert not (package / ".mcp.json").exists()
    assert not (package / ".app.json").exists()

    for skill_id in CODEX_DIRECTORY_SKILL_IDS:
        skill = package / "skills" / skill_id
        assert {
            path.relative_to(skill).as_posix()
            for path in skill.rglob("*")
            if path.is_file()
        } == {
            "SKILL.md",
            "agents/openai.yaml",
            "scripts/summarize_endor_artifact.py",
        }
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        assert f"endorctl agent api --agent-id {skill_id}" in text
        assert "$SKILL_DIR/scripts/summarize_endor_artifact.py" in text
        assert "python3 runtime/summarize_endor_artifact.py" not in text
        metadata = json.loads((skill / "agents" / "openai.yaml").read_text(encoding="utf-8"))
        assert metadata["policy"] == {"allow_implicit_invocation": True}

    setup = package / "skills" / CODEX_DIRECTORY_SETUP_SKILL_ID
    assert {
        path.relative_to(setup).as_posix()
        for path in setup.rglob("*")
        if path.is_file()
    } == {
        "SKILL.md",
        "agents/openai.yaml",
    }
    setup_text = (setup / "SKILL.md").read_text(encoding="utf-8")
    assert "plugin itself has no hosted MCP server" in setup_text
    assert "customer's local `endorctl`" in setup_text
    assert "does not bundle a custom-agent installer" in setup_text
    setup_metadata = json.loads(
        (setup / "agents" / "openai.yaml").read_text(encoding="utf-8")
    )
    assert setup_metadata["policy"] == {"allow_implicit_invocation": True}

    report = validate_package(generated_catalog.root)
    assert report["status"] == "passed"
    assert report["errors"] == []
    assert report["skill_ids"] == list(CODEX_DIRECTORY_ALL_SKILL_IDS)


def test_submission_validator_rejects_non_normalized_skill_frontmatter(
    tmp_path,
    generated_catalog: GeneratedCatalog,
):
    catalog = tmp_path / "catalog"
    shutil.copytree(generated_catalog.root, catalog)
    skill_path = (
        _package(catalog) / "skills" / "findings-browser" / "SKILL.md"
    )
    lines = skill_path.read_text(encoding="utf-8").splitlines()
    description_index = next(
        index for index, line in enumerate(lines) if line.startswith("description: ")
    )
    lines[description_index : description_index + 1] = [
        "description: |",
        "  Browses Endor findings with embedded",
        "  and trailing whitespace.",
    ]
    skill_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = validate_package(catalog)

    assert any(
        "skills/findings-browser/SKILL.md: name and description must use normalized text"
        in error
        for error in report["errors"]
    )


def test_partial_publication_preserves_official_directory_and_manifest_record(
    tmp_path,
    generated_catalog: GeneratedCatalog,
):
    catalog = tmp_path / "catalog"
    shutil.copytree(generated_catalog.root, catalog)
    before_digest = _tree_digest(_package(catalog))
    before_manifest = json.loads((catalog / "manifest.json").read_text(encoding="utf-8"))
    before_record = next(
        package
        for package in before_manifest["plugin_packages"]
        if package["host"] == "codex"
        and package.get("distribution_channel", "repository") == CODEX_DIRECTORY_CHANNEL
    )

    publish_recipes(
        [repo_root() / "source" / "agents" / "findings-browser" / "recipe.yaml"],
        catalog,
        include_plugins=True,
    )

    after_manifest = json.loads((catalog / "manifest.json").read_text(encoding="utf-8"))
    after_record = next(
        package
        for package in after_manifest["plugin_packages"]
        if package["host"] == "codex"
        and package.get("distribution_channel", "repository") == CODEX_DIRECTORY_CHANNEL
    )
    assert after_record == before_record
    assert _tree_digest(_package(catalog)) == before_digest


def test_official_directory_publisher_excludes_a_noncanonical_codex_id(tmp_path):
    """A codex-compatible agent outside the curated set is simply not in it.

    The directory package ships an exact curated list. Refusing to publish at
    all when the kit gains a twelfth agent coupled every new agent to this
    package; selecting the curated ids keeps the shipped set identical while
    letting the kit grow. Adding an agent to the directory stays a deliberate
    edit to CODEX_DIRECTORY_SKILL_IDS.
    """

    prepared = prepare_source_recipe(
        repo_root() / "source" / "agents" / "findings-browser" / "recipe.yaml"
    )
    unexpected = replace(
        prepared,
        recipe=replace(prepared.recipe, id="unexpected-workflow"),
    )

    # Alone, it is not the curated set, so there is no package to publish.
    assert publish_codex_directory_plugin_package((unexpected,), tmp_path) is None

    canonical = [
        prepare_source_recipe(
            repo_root() / "source" / "agents" / agent_id / "recipe.yaml"
        )
        for agent_id in CODEX_DIRECTORY_SKILL_IDS
    ]
    publication = publish_codex_directory_plugin_package(
        (*canonical, unexpected), tmp_path
    )

    assert publication is not None
    skills = {path.name for path in (tmp_path / CODEX_DIRECTORY_PACKAGE_ROOT / "skills").iterdir()}
    assert "unexpected-workflow" not in skills
    assert set(CODEX_DIRECTORY_SKILL_IDS) <= skills


def test_official_directory_publisher_rejects_a_duplicate_codex_id(tmp_path):
    prepared = prepare_source_recipe(
        repo_root() / "source" / "agents" / "findings-browser" / "recipe.yaml"
    )

    with pytest.raises(ValueError, match="duplicate ids: findings-browser"):
        publish_codex_directory_plugin_package((prepared, prepared), tmp_path)


def test_catalog_plugin_channels_round_trip_and_replace_independently(tmp_path):
    legacy = CatalogPluginPackage.from_manifest_record(
        {
            "host": "codex",
            "name": "endor-labs-agent-kit",
            "version": "1.0.0",
            "path": "plugins/codex/endor-labs-agent-kit",
            "included_agents": [],
            "artifacts": [],
        }
    )
    assert legacy.distribution_channel == "repository"

    official = CatalogPluginPackage(
        host="codex",
        name="endor-labs-agent-kit",
        version="1.0.0",
        path="plugins/codex-directory/endor-labs-agent-kit",
        included_agents=(),
        artifacts=(),
        distribution_channel="official-directory",
    )
    publication = HostArtifactPublication({})
    publication.write_plugin_packages(
        tmp_path,
        (legacy, official),
        replace_groups={("codex", "repository"), ("codex", "official-directory")},
    )
    replacement = CatalogPluginPackage(
        host="codex",
        name="endor-labs-agent-kit",
        version="2.0.0",
        path="plugins/codex/endor-labs-agent-kit",
        included_agents=(),
        artifacts=(),
    )
    publication.write_plugin_packages(
        tmp_path,
        (replacement,),
        replace_groups={("codex", "repository")},
    )

    packages = publication.catalog_plugin_packages(tmp_path)
    assert {
        (package.distribution_channel, package.version)
        for package in packages
    } == {("repository", "2.0.0"), ("official-directory", "1.0.0")}


def test_skill_local_helper_runs_once_from_unrelated_working_directory(
    tmp_path,
    generated_catalog: GeneratedCatalog,
):
    helper = (
        _package(generated_catalog.root)
        / "skills"
        / "findings-browser"
        / "scripts"
        / "summarize_endor_artifact.py"
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    endorctl = bin_dir / "endorctl"
    invocation_log = tmp_path / "invocations.log"
    endorctl.write_text(
        "#!/usr/bin/env python3\n"
        "import json, os\n"
        "with open(os.environ['ENDOR_STUB_LOG'], 'a', encoding='utf-8') as handle:\n"
        "    handle.write('called\\n')\n"
        "print(json.dumps({'list': {'objects': [{'uuid': 'one'}, {'uuid': 'two'}]}}))\n",
        encoding="utf-8",
    )
    endorctl.chmod(0o755)
    unrelated = tmp_path / "unrelated-project"
    unrelated.mkdir()

    completed = subprocess.run(
        [
            sys.executable,
            str(helper.resolve()),
            "capture",
            "--",
            str(endorctl),
            "agent",
            "api",
            "--agent-id",
            "findings-browser",
            "list",
            "-r",
            "Finding",
            "--field-mask",
            "uuid",
            "-o",
            "json",
        ],
        cwd=unrelated,
        env={"ENDOR_STUB_LOG": str(invocation_log)},
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)
    assert summary["status"] == "valid"
    assert summary["row_count"] == 2
    assert summary["unique_count"] == 2
    assert summary["artifact_ref"]
    assert summary["sha256"]
    assert summary["bytes"] > 0
    assert invocation_log.read_text(encoding="utf-8").splitlines() == ["called"]


def test_submission_archive_is_deterministic_and_has_one_plugin_root(
    tmp_path,
    generated_catalog: GeneratedCatalog,
):
    first = build_archive(
        generated_catalog.root,
        tmp_path / "first",
        ai_plugins_sha="a" * 40,
        agent_kit_source_sha="b" * 40,
    )
    second = build_archive(
        generated_catalog.root,
        tmp_path / "second",
        ai_plugins_sha="a" * 40,
        agent_kit_source_sha="b" * 40,
    )
    first_archive, first_checksum, first_validation, first_attestation = first
    second_archive = second[0]

    assert hashlib.sha256(first_archive.read_bytes()).hexdigest() == hashlib.sha256(
        second_archive.read_bytes()
    ).hexdigest()
    assert first_checksum.read_text(encoding="utf-8").startswith(
        hashlib.sha256(first_archive.read_bytes()).hexdigest()
    )
    assert json.loads(first_validation.read_text(encoding="utf-8"))["status"] == "passed"
    attestation = json.loads(first_attestation.read_text(encoding="utf-8"))
    assert attestation["ai_plugins_sha"] == "a" * 40
    assert attestation["agent_kit_source_sha"] == "b" * 40
    with zipfile.ZipFile(first_archive) as bundle:
        names = bundle.namelist()
        assert names
        assert all(name.startswith("endor-labs-agent-kit/") for name in names)
        assert all(".." not in Path(name).parts for name in names)


def test_directory_manifest_carries_the_published_listing_metadata():
    interface = _codex_directory_manifest(package_version())["interface"]

    # The Universal Plugins Directory portal imports listing presentation from
    # the manifest and requires the support, privacy, and terms URLs. These
    # values are the ones already published and accepted for the live listing.
    assert interface["category"] == "Security"
    assert interface["longDescription"] == (
        "Packaged AppSec workflows for SCA remediation, AI SAST triage, "
        "CI/CD posture, malware response, findings review, Endor Labs setup, "
        "and more."
    )
    assert interface["capabilities"] == [
        "Security",
        "Remediation",
        "Investigation",
        "Application Security",
        "Agentic Workflows",
        "Agentic Remediation",
        "Agentic AppSec",
    ]
    for key, url in {
        "websiteURL": "https://www.endorlabs.com/",
        "supportURL": "https://www.endorlabs.com/lp/contact-us",
        "privacyPolicyURL": "https://www.endorlabs.com/legal/privacy-policy",
        "termsOfServiceURL": "https://www.endorlabs.com/legal/terms-of-use",
    }.items():
        assert interface[key] == url
        assert url.startswith("https://")


def _rewrite_directory_manifest(catalog: Path, mutate) -> None:
    manifest_path = _package(catalog) / ".codex-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    mutate(manifest["interface"])
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        pytest.param(
            lambda interface: interface.pop("supportURL"),
            "plugin.json: interface.supportURL is required",
            id="missing-support-url",
        ),
        pytest.param(
            lambda interface: interface.__setitem__(
                "privacyPolicyURL", "http://www.endorlabs.com/legal/privacy-policy"
            ),
            "plugin.json: interface.privacyPolicyURL must be an https URL with a hostname",
            id="http-privacy-url",
        ),
        pytest.param(
            lambda interface: interface.__setitem__("termsOfServiceURL", "https:///terms"),
            "plugin.json: interface.termsOfServiceURL must be an https URL with a hostname",
            id="terms-url-without-host",
        ),
    ],
)
def test_submission_validator_rejects_missing_or_insecure_listing_urls(
    tmp_path,
    generated_catalog: GeneratedCatalog,
    mutate,
    expected,
):
    catalog = tmp_path / "catalog"
    shutil.copytree(generated_catalog.root, catalog)
    _rewrite_directory_manifest(catalog, mutate)

    report = validate_package(catalog)

    # Editing plugin.json without refreshing manifest.json also trips the hash
    # and size checks, so assert on the URL error specifically.
    assert any(expected in error for error in report["errors"]), report["errors"]
