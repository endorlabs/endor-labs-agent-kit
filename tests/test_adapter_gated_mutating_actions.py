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


def test_sender_action_takes_the_request_plan_as_an_input(tmp_path):
    """The plan rides inside the call the adapter already confirms.

    The agent derives a request pair and emits it, and until now the only way
    that document reached ``endorctl`` was a human copying it out of an answer,
    inventing a path, saving it and editing the command to match. The obvious
    shortcut -- give the agent a write tool -- is not available: host tool
    permissions carry no path dimension, so granting ``Write`` grants every
    path the invoking user can write, permanently, to produce one throwaway
    JSON document.

    Declaring the plan an input of ``run-target-validation`` moves the document
    without moving that line. The agent already requests this action, which
    sends real attack traffic at an authorized target; a document carried
    inside that request needs no second trust decision of its own.

    This declares a contract and nothing more. The kit ships no adapter, so
    the assertion here is that an adapter now has a declared place to receive
    the plan, not that any host fills it.
    """

    recipe_path, _ = _stage(tmp_path, mutate_action=lambda action: None)
    data = yaml.safe_load(
        (recipe_path.parent / "actions.yaml").read_text(encoding="utf-8")
    )
    sender = next(a for a in data["actions"] if a["id"] == SENDER_ACTION)

    assert "request_plan" in sender["inputs"]
    assert sender["confirmation_required"] is True, (
        "the plan rides inside the confirmed call; the confirmation itself "
        "is not what this change touches"
    )
    assert sender["availability"] == "requires_adapter"


def test_sender_notes_bound_what_declaring_the_input_buys(tmp_path):
    """Three claims a reader of the contract must be able to check.

    A reader who takes ``request_plan`` to mean the friction is gone on merge
    would be wrong, and a host author who confirms the target and the finding
    but not the plan would ship a gate weaker than it looks.
    """

    recipe_path, _ = _stage(tmp_path, mutate_action=lambda action: None)
    data = yaml.safe_load(
        (recipe_path.parent / "actions.yaml").read_text(encoding="utf-8")
    )
    notes = next(a for a in data["actions"] if a["id"] == SENDER_ACTION)["notes"]

    # The value is the document. An adapter author who mirrors the CLI would
    # otherwise read the input as a path, and the value is model-composed:
    # a path would let the agent choose which local file endorctl parses.
    assert "never a filesystem path" in notes
    assert "rejects the call" in notes

    # The plan is composed from attacker-influenceable bytes -- application
    # source and AI SAST finding text -- so the two ways an adapter turns this
    # input into a vulnerability are argv and a content-derived path.
    assert "never reaches a shell command line" in notes
    assert "never derives its path from plan content" in notes
    assert "that file is the adapter's" in notes

    assert "The confirmation does not change" in notes
    assert "the target, the finding, and the plan" in notes
    assert "ships no adapter implementation" in notes


def test_sender_notes_claim_no_transport_this_repo_cannot_attest():
    """The contract states a property, not a mechanism it cannot check.

    An earlier draft of these notes said the adapter hands the plan to
    endorctl on standard input, and hung "so no file is created" on that.
    Nothing in this repository attests a stdin mode: the only plan interface
    named anywhere here takes a path. The claim was unverifiable from this
    side, and a security contract that asserts another binary's runtime
    behaviour is wrong in both directions -- false if the mode does not
    exist, and a published detail of an interface this repo does not own if
    it does.

    What the notes may say is what must be true of the adapter regardless of
    how it feeds the binary, which is what they now say.
    """

    actions_path = (
        repo_root() / "source" / "agents" / AGENT_ID / "actions.yaml"
    )
    data = yaml.safe_load(actions_path.read_text(encoding="utf-8"))
    notes = next(a for a in data["actions"] if a["id"] == SENDER_ACTION)["notes"]

    for unattested in ("standard input", "stdin", "no file is created"):
        assert unattested not in notes, unattested


def test_read_only_recipe_still_may_not_declare_mutations(tmp_path):
    recipe_path, _ = _stage(tmp_path, mutate_action=lambda action: None)
    data = yaml.safe_load(recipe_path.read_text(encoding="utf-8"))
    data["mutations"] = ["write_files"]
    recipe_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    errors = validate_recipe_file(recipe_path)
    assert any("read_only recipes must leave this field empty" in error for error in errors)
