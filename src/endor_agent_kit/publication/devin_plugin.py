"""Devin Marketplace MCP plugin package publication."""

from __future__ import annotations

from dataclasses import dataclass
import json
import shutil
from pathlib import Path

from endor_agent_kit.catalog_schema import CatalogPluginPackage
from endor_agent_kit.publication.mcp_support import (
    ENDOR_MCP_SERVER_NAME,
    endor_mcp_server_config,
)
from endor_agent_kit.publication.plugin_package_common import (
    package_version,
    plugin_packages_readme,
)

DEVIN_HOST = "devin"
DEVIN_PLUGIN_NAME = "endor-labs"
DEVIN_PLUGIN_DISPLAY_NAME = "Endor Labs"
DEVIN_PLUGIN_PACKAGE_ROOT = Path("plugins") / DEVIN_HOST / DEVIN_PLUGIN_NAME
DEVIN_SOURCE_ROOT = Path("source") / "plugin-support" / "devin"
DEVIN_SKILL_IDS = (
    "endor-sast",
    "endor-sca",
    "endor-secrets",
)


@dataclass(frozen=True)
class PluginPackagePublication:
    """Result of publishing one generated plugin package."""

    package_record: CatalogPluginPackage
    written: tuple[Path, ...]


def publish_devin_plugin_package(destination: Path) -> PluginPackagePublication:
    """Publish the Devin Marketplace Endor Labs MCP package."""

    source_root = _resolve_source_root()
    package_dir = destination / DEVIN_PLUGIN_PACKAGE_ROOT
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir(parents=True)
    (package_dir / ".devin-plugin").mkdir()
    (package_dir / "skills").mkdir()

    written: list[Path] = []
    version = package_version()

    manifest_path = package_dir / ".devin-plugin" / "plugin.json"
    manifest_path.write_text(
        json.dumps(_devin_plugin_manifest(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    written.append(manifest_path)

    readme_source = source_root / "README.md"
    readme = package_dir / "README.md"
    readme.write_text(readme_source.read_text(encoding="utf-8"), encoding="utf-8")
    written.append(readme)

    logo_source = source_root / "logo.png"
    logo = package_dir / "logo.png"
    shutil.copy2(logo_source, logo)
    written.append(logo)

    for skill_id in DEVIN_SKILL_IDS:
        skill_source = source_root / "skills" / skill_id / "SKILL.md"
        if not skill_source.is_file():
            raise FileNotFoundError(f"{skill_source}: missing Devin skill source")
        skill_dir = package_dir / "skills" / skill_id
        skill_dir.mkdir(parents=True)
        skill = skill_dir / "SKILL.md"
        skill.write_text(skill_source.read_text(encoding="utf-8"), encoding="utf-8")
        written.append(skill)

    plugins_readme = destination / "plugins" / "README.md"
    plugins_readme.parent.mkdir(parents=True, exist_ok=True)
    plugins_readme.write_text(plugin_packages_readme(), encoding="utf-8")
    written.append(plugins_readme)

    package_record = CatalogPluginPackage.from_published_package(
        destination,
        host=DEVIN_HOST,
        name=DEVIN_PLUGIN_NAME,
        display_name=DEVIN_PLUGIN_DISPLAY_NAME,
        version=version,
        package_dir=package_dir,
        included_agents=(),
        distribution_channel="repository",
    )
    return PluginPackagePublication(
        package_record=package_record,
        written=tuple(written),
    )


def _resolve_source_root() -> Path:
    """Return the Devin package source directory from the Agent Kit checkout."""

    candidates = (
        Path.cwd() / DEVIN_SOURCE_ROOT,
        Path(__file__).resolve().parents[3] / DEVIN_SOURCE_ROOT,
    )
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError(
        f"{DEVIN_SOURCE_ROOT}: missing Devin plugin source package"
    )


def _devin_plugin_manifest() -> dict[str, object]:
    """Return the Devin Marketplace plugin.json payload (env-only MCP launch)."""

    return {
        "name": DEVIN_PLUGIN_NAME,
        "displayName": DEVIN_PLUGIN_DISPLAY_NAME,
        "description": (
            "Scan dependencies, secrets, and code with Endor Labs, "
            "check package risk, and run AI security reviews"
        ),
        "shortDescription": "Dependency, secret and code scanning",
        "logo": "logo.png",
        "homepage": "https://www.endorlabs.com",
        "repository": "https://github.com/endorlabs/ai-plugins",
        "keywords": ["Security", "SAST"],
        "mcpServers": {
            ENDOR_MCP_SERVER_NAME: endor_mcp_server_config(include_type=False),
        },
    }
