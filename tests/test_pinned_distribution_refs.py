"""A signed catalog must not tell a user to clone a ref that does not exist.

Three releases shipped that way. 2.3.0, 2.3.1 and 2.3.2 were each built,
signed, verified against the pinned public key and published while the
distribution repository held no 2.3.x ref, so the Antigravity install line in
every one of them failed at `git clone`. Nothing here was broken, which is why
nothing here noticed: the missing half lived in another repository.

These tests cover the parser only. Whether a ref resolves is a question about
a remote, so the release workflow asks it and the suite stays offline.
"""

from __future__ import annotations

import json
import sys

from conftest import repo_root

sys.path.insert(0, str(repo_root() / "scripts"))

from validate_pinned_distribution_refs import pinned_refs  # noqa: E402


def _catalog(*commands: tuple[str, str]) -> dict:
    return {
        "agents": [
            {
                "id": "an-agent",
                "install": [
                    {"host": host, "command": command} for host, command in commands
                ],
            }
        ]
    }


def test_the_real_catalog_pins_at_least_one_distribution_ref():
    """The check is worthless if it finds nothing in the artifact it guards."""

    catalog = json.loads(
        (repo_root() / "catalog.json").read_text(encoding="utf-8")
    )

    pins = pinned_refs(catalog)

    assert pins, "no `git clone --branch` install command was recognised"
    assert all(pin.ref for pin in pins)
    assert all(pin.url.startswith("https://") for pin in pins)


def test_every_pinned_ref_in_the_real_catalog_is_the_package_version():
    """A pin that drifts from the released version points at the wrong tree."""

    root = repo_root()
    catalog = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    version = next(
        line.split("=", 1)[1].strip().strip('"')
        for line in (root / "pyproject.toml").read_text(encoding="utf-8").splitlines()
        if line.startswith("version =")
    )

    assert {pin.ref for pin in pinned_refs(catalog)} == {version}


def test_the_depth_flag_between_clone_and_branch_does_not_hide_a_pin():
    """One generator writes `--depth 1` and another writes nothing."""

    catalog = _catalog(
        ("gemini", "git clone --depth 1 --branch 9.9.9 https://example.test/x ai-plugins"),
        ("antigravity", "git clone --branch 9.9.9 https://example.test/y dir"),
    )

    assert {(pin.url, pin.ref) for pin in pinned_refs(catalog)} == {
        ("https://example.test/x", "9.9.9"),
        ("https://example.test/y", "9.9.9"),
    }


def test_a_pin_is_reported_once_per_repository_and_ref():
    """Twelve agents repeat one install line; a reader wants one row."""

    catalog = {
        "agents": [
            {
                "id": f"agent-{n}",
                "install": [
                    {
                        "host": "antigravity",
                        "command": "git clone --branch 1.0.0 https://example.test/x d",
                    }
                ],
            }
            for n in range(12)
        ]
    }

    assert len(pinned_refs(catalog)) == 1


def test_a_multi_line_command_is_read_past_its_first_line():
    """The Antigravity command is a clone, a validate and an install."""

    command = (
        "git clone --branch 2.0.0 https://example.test/x endor-ai-plugins-2.0.0\n"
        "agy plugin validate ./endor-ai-plugins-2.0.0/plugins/antigravity/p\n"
        "agy plugin install ./endor-ai-plugins-2.0.0/plugins/antigravity/p"
    )

    pins = pinned_refs(_catalog(("antigravity", command)))

    assert [(pin.url, pin.ref) for pin in pins] == [("https://example.test/x", "2.0.0")]


def test_an_install_command_without_a_clone_contributes_no_pin():
    """The Claude and Cursor lines are marketplace commands, not clones."""

    catalog = _catalog(
        ("claude-code", "/plugin marketplace add endorlabs/ai-plugins"),
        ("cursor", "/add-plugin endorlabs"),
    )

    assert pinned_refs(catalog) == []


def test_the_remote_url_gains_a_git_suffix_only_when_it_lacks_one():
    """`git ls-remote` takes either, but the two must not count as two repos."""

    pins = pinned_refs(
        _catalog(
            ("a", "git clone --branch 1.0.0 https://example.test/x repo"),
            ("b", "git clone --branch 1.0.0 https://example.test/y.git repo"),
        )
    )
    remotes = {pin.remote for pin in pins}

    assert remotes == {"https://example.test/x.git", "https://example.test/y.git"}


def test_the_where_field_names_the_agent_and_host_that_wrote_the_pin():
    """A failure has to be findable; the ref alone does not say who wrote it."""

    pins = pinned_refs(
        _catalog(("antigravity", "git clone --branch 3.0.0 https://example.test/x d")),
        where="built/catalog.json",
    )

    assert pins[0].where == "built/catalog.json: agent an-agent, host antigravity"


def test_a_non_string_command_is_skipped_rather_than_raising():
    """A malformed entry must not take the release down with a TypeError."""

    assert pinned_refs({"agents": [{"id": "x", "install": [{"command": None}]}]}) == []
    assert pinned_refs({"agents": [{"id": "x"}]}) == []
    assert pinned_refs({}) == []
