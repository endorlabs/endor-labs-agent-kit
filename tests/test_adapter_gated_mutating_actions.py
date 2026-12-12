"""A non-mutating recipe may declare a mutating action only behind an adapter.

``continuous-pentesting`` is the first recipe of that shape: ``read_only`` with no
write capability, but carrying one action whose side effect is a request sent
at a target. Before these rules, nothing stopped such a recipe from declaring
that action ``availability: available`` with ``confirmation_required: false`` --
the guardrail that checks mutating actions returned early for any recipe whose
own ``safety_class`` was not ``mutating``.
"""

from __future__ import annotations

import shutil

import yaml

from conftest import repo_root
from endor_agent_kit.guardrails import check_catalog_guardrails
from endor_agent_kit.validator import validate_recipe_file

AGENT_ID = "continuous-pentesting"
SENDER_ACTION = "run-target-validation"


def _stage(tmp_path, *, mutate_action):
    """Copy the real agent into a scratch catalog and bend one action."""

    source_root = tmp_path / "source" / "agents" / AGENT_ID
    shutil.copytree(repo_root() / "source" / "agents" / AGENT_ID, source_root)

    actions_path = source_root / "actions.yaml"
    data = yaml.safe_load(actions_path.read_text(encoding="utf-8"))
    for action in data["actions"]:
        if action["id"] == SENDER_ACTION:
            mutate_action(action)
    actions_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return source_root / "recipe.yaml", tmp_path


def test_unmodified_agent_passes_both_gates(tmp_path):
    recipe_path, catalog_root = _stage(tmp_path, mutate_action=lambda action: None)

    assert validate_recipe_file(recipe_path) == []
    assert not [
        error
        for error in check_catalog_guardrails(catalog_root)
        if SENDER_ACTION in error
    ]


def test_validator_rejects_a_directly_available_mutating_action(tmp_path):
    def make_available(action):
        action["availability"] = "available"

    recipe_path, _ = _stage(tmp_path, mutate_action=make_available)

    errors = validate_recipe_file(recipe_path)
    assert any(
        "may only declare a mutating action as requires_adapter or unavailable" in error
        for error in errors
    ), errors


def test_guardrails_reject_a_directly_available_mutating_action(tmp_path):
    def make_available(action):
        action["availability"] = "available"

    _, catalog_root = _stage(tmp_path, mutate_action=make_available)

    errors = check_catalog_guardrails(catalog_root)
    assert any(
        SENDER_ACTION in error and "must be requires_adapter or unavailable" in error
        for error in errors
    ), errors


def test_guardrails_reject_dropping_confirmation_on_a_read_only_recipe(tmp_path):
    """The check that used to be skipped entirely for a read_only recipe."""

    def drop_confirmation(action):
        action["confirmation_required"] = False

    _, catalog_root = _stage(tmp_path, mutate_action=drop_confirmation)

    errors = check_catalog_guardrails(catalog_root)
    assert any(
        SENDER_ACTION in error and "must require confirmation" in error
        for error in errors
    ), errors


def test_read_only_recipe_still_may_not_declare_mutations(tmp_path):
    recipe_path, _ = _stage(tmp_path, mutate_action=lambda action: None)
    data = yaml.safe_load(recipe_path.read_text(encoding="utf-8"))
    data["mutations"] = ["write_files"]
    recipe_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    errors = validate_recipe_file(recipe_path)
    assert any("read_only recipes must leave this field empty" in error for error in errors)
