#!/usr/bin/env python3
"""Refuse to publish a catalog whose install commands pin a ref nobody can clone.

Every host install line in the catalog pins a ref of the public distribution
repository -- ``git clone --branch <ref> <repo>``. Nothing creates that ref as
part of a release, and until this check existed nothing noticed when it was
missing: the catalog was built, signed, verified against the pinned key and
published, and the install line it carried pointed at nothing.

That is not a hypothetical. The 2.3.0, 2.3.1 and 2.3.2 catalogs were each
tagged and signed here while the distribution repository held no 2.3.x ref at
all, so every reader who followed the Antigravity line got a clone failure.
The releases looked healthy from this side, because the only thing that was
wrong lived in another repository.

The parser is pure and the remote lookup is a separate step, so the shapes can
be tested offline and only the release needs the network.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, NamedTuple

# `git clone [flags] --branch <ref> <url> [dir]`. What sits between `clone` and
# `--branch` varies by host and is not always a flag: one generator writes
# `--depth 1`, whose `1` is a bare value, and another writes nothing. Skipping
# any token that is not `--branch` covers both without enumerating flags, and
# without the `--depth 1` form slipping past unrecognised.
_CLONE_RE = re.compile(
    r"git\s+clone\s+(?:(?!--branch\b)\S+\s+)*?"
    r"--branch\s+(?P<ref>\S+)\s+(?P<url>\S+)"
)


class PinnedRef(NamedTuple):
    """One `--branch <ref> <url>` pair, and where it was written."""

    url: str
    ref: str
    where: str

    @property
    def remote(self) -> str:
        """The URL in the form `git ls-remote` takes."""

        return self.url if self.url.endswith(".git") else f"{self.url}.git"


def pinned_refs(catalog: dict, where: str = "catalog.json") -> list[PinnedRef]:
    """Every distribution ref the catalog's install commands pin.

    Reads the rendered command text rather than the generators, because the
    generators are what this check exists to catch: three of them build a
    clone line independently, and a fourth added later would be found here
    without being registered anywhere.
    """

    found: dict[tuple[str, str], PinnedRef] = {}
    for agent in catalog.get("agents", []):
        agent_id = agent.get("id", "<unknown>")
        for install in agent.get("install", []):
            command = install.get("command")
            if not isinstance(command, str):
                continue
            host = install.get("host", "<unknown>")
            for match in _CLONE_RE.finditer(command):
                pin = PinnedRef(
                    url=match.group("url"),
                    ref=match.group("ref"),
                    where=f"{where}: agent {agent_id}, host {host}",
                )
                found.setdefault((pin.url, pin.ref), pin)
    return sorted(found.values())


def unresolved(pins: Iterable[PinnedRef]) -> list[tuple[PinnedRef, str]]:
    """The pins that no tag or branch of their repository resolves."""

    failures: list[tuple[PinnedRef, str]] = []
    for pin in pins:
        try:
            completed = subprocess.run(
                [
                    "git",
                    "ls-remote",
                    "--exit-code",
                    pin.remote,
                    f"refs/tags/{pin.ref}",
                    f"refs/heads/{pin.ref}",
                ],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as error:  # pragma: no cover
            failures.append((pin, f"could not reach the remote: {error}"))
            continue
        if completed.returncode != 0:
            detail = completed.stderr.strip() or "no matching tag or branch"
            failures.append((pin, detail))
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="path to the built catalog.json")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="list the pinned refs without resolving them against the remote",
    )
    args = parser.parse_args()

    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    pins = pinned_refs(catalog, where=str(args.catalog))

    if not pins:
        print(
            f"::error title=No pinned distribution ref::{args.catalog} carries no "
            "`git clone --branch` install command. Either the catalog lost its "
            "install lines or this check no longer matches how they are written; "
            "both are release-blocking, because the check silently passes either way."
        )
        return 1

    for pin in pins:
        print(f"pinned {pin.ref} of {pin.url}  ({pin.where})")

    if args.offline:
        return 0

    failures = unresolved(pins)
    for pin, detail in failures:
        print(
            f"::error title=Pinned ref does not exist::{pin.where} tells a user to "
            f"clone `{pin.ref}` of {pin.url}, and that ref does not resolve "
            f"({detail}). Create it in the distribution repository at the commit "
            "carrying this version's generated artifacts, then re-run this release. "
            "Publishing now would sign a catalog whose install command cannot be "
            "followed."
        )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
