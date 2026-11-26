"""Where a project keeps things, in either of the two layouts the lab template ships.

Results-first (template v0.10.0 on, analysis flavour)::

    scripts/<lang>/  intermediate/NN_<step>/  results/  figures/  info/  data/

Legacy (every earlier project, and the pipeline flavour for good, because nf-core
lint and sync depend on its tree)::

    scripts/<lang>/  bin/  outputs/NN_<step>/  deliverables/  knowledge/  settings/

One rule decides which a tree is: it is legacy while any directory only the legacy
layout has is present. The template's migration moves all of them in one commit,
so a tree is never half of each. Every reader in labcore asks this module rather
than spelling a directory itself.
"""

from __future__ import annotations

from pathlib import Path

LEGACY_ONLY = ("outputs", "deliverables", "knowledge", "settings")

# New first: a migrated tree must never fall back to a stale copy left behind.
SETTINGS_DIRS = (Path("info") / "settings", Path("settings"))

STEP_DEPTH = 3  # intermediate / NN_<step> / <file>


def is_legacy(root: Path | str) -> bool:
    """True when the tree still has a directory only the legacy layout uses."""
    return any((Path(root) / name).is_dir() for name in LEGACY_ONLY)


def knowledge_dir(root: Path | str) -> Path:
    """The orientation directory: ``knowledge/`` or ``info/knowledge/``."""
    root = Path(root)
    return root / "knowledge" if is_legacy(root) else root / "info" / "knowledge"


def step_root(root: Path | str) -> str:
    """Top-level directory that holds ``NN_<step>/``: ``outputs`` or ``intermediate``."""
    return "outputs" if is_legacy(root) else "intermediate"


def result_roots(root: Path | str) -> tuple[str, ...]:
    """Top-level directories whose files carry ``YYYY-MM-DD_description_vN``."""
    return ("deliverables",) if is_legacy(root) else ("results", "figures")


def exempt_roots(root: Path | str) -> tuple[str, ...]:
    """Top-level directories named by nf-core, never renamed.

    Legacy ``results/`` is an nf-core run tree. In the results-first layout that
    name means dated tables, and a run tree lives under ``intermediate/`` instead,
    where :func:`is_run_tree` exempts it.
    """
    return ("results",) if is_legacy(root) else ()


def is_run_tree(rel: str) -> bool:
    """True for a results-first path below its step directory, or a Slurm log.

    ``intermediate/NN_<step>/<file>`` is a step output and named by its script;
    anything deeper is a tool's own tree (an nf-core ``results/``, a ``work/``)
    and keeps the tool's names. ``intermediate/logs/`` is Slurm's.
    """
    parts = rel.strip("/").split("/")
    return parts[0] == "intermediate" and (len(parts) > STEP_DEPTH or parts[1:2] == ["logs"])


def find_settings(directory: Path, name: str) -> Path | None:
    """The settings file ``name`` under ``directory``, from whichever layout holds it."""
    for sub in SETTINGS_DIRS:
        if (directory / sub / name).is_file():
            return directory / sub / name
    return None
