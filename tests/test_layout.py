"""The two layouts, decided in one place (labcore.layout) and obeyed by every reader."""

from __future__ import annotations

from pathlib import Path

import pytest

from labcore import layout
from labcore.labdocs.lint import lint_project
from labcore.paths import _find_settings

STEP = """#!/usr/bin/env python3
# /// codebase-meta
# name: count_reads
# order: 10
# summary: Count reads.
# outputs:
{outputs}
# next: final
# ///
"""


def write(root: Path, rel: str, text: str = "x\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def step_with(root: Path, *paths: str) -> None:
    outputs = "\n".join(f"#   - path: {p}\n#     desc: d" for p in paths)
    write(root, "scripts/python/count_reads.py", STEP.format(outputs=outputs))
    write(root, ".labtemplate.yml", "conformance: 3\nfrozen: false\nnaming_exempt: []\n")


def ld003(root: Path) -> list[str]:
    return [f.message for f in lint_project(root, level=3) if f.code in {"LD003", "LD010"}]


@pytest.mark.parametrize("marker", layout.LEGACY_ONLY)
def test_any_legacy_only_directory_makes_the_tree_legacy(tmp_path: Path, marker: str) -> None:
    assert not layout.is_legacy(tmp_path)
    (tmp_path / marker).mkdir()
    assert layout.is_legacy(tmp_path)
    assert layout.step_root(tmp_path) == "outputs"
    assert layout.knowledge_dir(tmp_path) == tmp_path / "knowledge"


def test_results_first_tree_names_its_steps_and_results(tmp_path: Path) -> None:
    step_with(
        tmp_path,
        "intermediate/10_count_reads/out_count_reads_table.tsv",
        "results/2026-11-26_read_counts_v1.tsv",
        "figures/2026-11-26_read_counts_v1_white.pdf",
    )
    assert ld003(tmp_path) == []


def test_results_first_tree_rejects_undated_results_and_unnamed_steps(tmp_path: Path) -> None:
    step_with(
        tmp_path,
        "intermediate/10_count_reads/table.tsv",
        "results/read_counts.tsv",
        "figures/read_counts.pdf",
    )
    found = " ".join(ld003(tmp_path))
    assert "out_count_reads_<descriptor>" in found
    assert found.count("YYYY-MM-DD_description_vN") == 2


def test_a_run_tree_under_intermediate_keeps_its_tools_names(tmp_path: Path) -> None:
    step_with(
        tmp_path,
        "intermediate/10_count_reads/results/star_salmon/salmon.merged.gene_counts.tsv",
        "intermediate/logs/count_reads.out",
    )
    assert ld003(tmp_path) == []


def test_a_legacy_tree_keeps_its_regimes(tmp_path: Path) -> None:
    """results/ is nf-core's there, and deliverables/ carries the date rule."""
    (tmp_path / "outputs").mkdir()
    step_with(
        tmp_path,
        "outputs/10_count_reads/out_count_reads_table.tsv",
        "results/star_salmon/salmon.merged.gene_counts.tsv",
        "deliverables/2026-11-26_read_counts_v1.tsv",
    )
    assert ld003(tmp_path) == []


def test_a_legacy_output_in_a_migrated_tree_is_sent_to_intermediate(tmp_path: Path) -> None:
    step_with(tmp_path, "outputs/10_count_reads/out_count_reads_table.tsv")
    assert ld003(tmp_path) == [
        "output 'outputs/10_count_reads/out_count_reads_table.tsv' is outside intermediate/; "
        "it belongs at 'intermediate/10_count_reads/out_count_reads_table.tsv'"
    ]


def test_settings_resolve_new_first_then_legacy(tmp_path: Path) -> None:
    legacy = write(tmp_path, "settings/paths.toml", "[roots]\n")
    assert _find_settings(tmp_path) == legacy
    new = write(tmp_path, "info/settings/paths.toml", "[roots]\n")
    assert _find_settings(tmp_path) == new
