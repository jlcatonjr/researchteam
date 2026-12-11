"""Issue #236: false "uncited" [PE] advisories from scripts/check_citation_integrity.sh.

Every name, title and URL here and in tests/fixtures/citation_advisories/ is invented.
Each test runs under the C locale and a UTF-8 locale, since the matchers handle non-ASCII bytes.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_citation_integrity.sh"
FIXTURE = ROOT / "tests" / "fixtures" / "citation_advisories"


def _utf8_locale():
    """A UTF-8 locale parameter, skipped with a reason when the host has none; C always runs."""
    try:
        out = subprocess.run(["locale", "-a"], capture_output=True, text=True).stdout.split()
    except OSError:
        return pytest.param("UTF-8", marks=pytest.mark.skip(reason="no `locale` command to list a UTF-8 locale"))
    for name in ("C.UTF-8", "C.utf8", "en_US.UTF-8", "en_US.utf8"):
        if name in out:
            return name
    return pytest.param("UTF-8", marks=pytest.mark.skip(reason="no UTF-8 locale installed (locale -a)"))


LOCALES = ["C", _utf8_locale()]


def run(root: Path, locale: str, *args: str, **env: str) -> subprocess.CompletedProcess:
    full = {**os.environ, "RT_ROOT": str(root), "LC_ALL": locale, **env}
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=full,
                          encoding="utf-8")


def pe_line(stdout: str) -> str:
    lines = [ln.strip() for ln in stdout.splitlines() if "NEEDS-REVIEW[PE]" in ln]
    assert len(lines) <= 1, lines
    return lines[0] if lines else ""


def entry(key: str, author: str, year: int) -> str:
    return (f"@article{{{key},\n  author = {{{author}}},\n  title = {{An Invented Study of Nothing}},\n"
            f"  year = {{{year}}},\n  url = {{https://example.org/invented/{key}}}\n}}\n")


CONTROL = entry("forgotten1999", "Forgotten, Kappa", 1999)  # truly uncited in every case

CASES = {
    "two_authors_and": ("Example, Alpha and Sample, Beta", "A claim (Example and Sample 2001).\n"),
    "two_authors_ampersand": ("Example, Alpha and Sample, Beta", "A claim (Example & Sample 2001).\n"),
    "three_authors": ("Example, Alpha and Sample, Beta and Other, Chi", "A claim (Example, Sample, and Other 2001).\n"),
    "et_al": ("Example, Alpha and Sample, Beta and Other, Chi", "A claim (Crowd 1990; Example et al. 2001).\n"),
    "narrative_et_al": ("Example, Alpha and Sample, Beta and Other, Chi", "As shown by Example et al. (2001), nothing.\n"),
    "narrative_line_start": ("Example, Alpha", "Example (2001) shows nothing.\n"),
    "non_ascii": ("Künsch, Zeta", "A claim (Künsch 2001).\n"),
    "non_ascii_initial": ("Ørsted, Eta", "A claim (Ørsted 2001).\n"),
    "bulleted_reference": ("Listed, Eta", "A claim with a footnote.\n\n## References\n\n"
                           "- Listed, Eta. 2001. *An Invented Study of Nothing*. https://example.org/x\n"),
    "numbered_reference": ("Listed, Eta", "A claim with a footnote.\n\n## References\n\n"
                           "1. Listed, Eta. 2001. *An Invented Study of Nothing*. https://example.org/x\n"),
    "pandoc_bracket_key": ("Keyholder, Iota", "A claim [@target2001, p. 3].\n"),
    "pandoc_bare_key": ("Keyholder, Iota", "As @target2001 argues, nothing.\n"),
}


def project(tmp_path: Path, author: str, body: str, extra: dict[str, str] | None = None) -> Path:
    proj = tmp_path / "Projects" / "Case"
    (proj / "references").mkdir(parents=True)
    (proj / "references" / "bibliography.bib").write_text(entry("target2001", author, 2001) + CONTROL,
                                                          encoding="utf-8")
    (proj / "01-article.md").write_text("# Invented\n\n" + body, encoding="utf-8")
    for rel, text in (extra or {}).items():
        (proj / rel).parent.mkdir(parents=True, exist_ok=True)
        (proj / rel).write_text(text, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("case", sorted(CASES))
def test_a_cited_entry_is_not_reported_uncited(tmp_path, case, locale):
    author, body = CASES[case]
    r = run(project(tmp_path, author, body), locale)
    assert r.returncode == 0, r.stdout + r.stderr
    assert pe_line(r.stdout) == ("NEEDS-REVIEW[PE] 1 bibliography entries appear uncited in deliverables "
                                 "(e.g. forgotten1999)"), r.stdout


@pytest.mark.parametrize("locale", LOCALES)
def test_a_subdirectory_citation_counts_only_when_opted_in(tmp_path, locale):
    root = project(tmp_path, "Deeper, Theta", "A claim (Somebody 1990).\n",
                   {"notes/extra.md": "A note (Deeper 2001).\n", "references/notes.md": "(Forgotten 1999)\n"})
    default = pe_line(run(root, locale).stdout)
    assert "2 bibliography entries" in default and "target2001" in default
    opted = pe_line(run(root, locale, CITATION_INTEGRITY_SUBDIR_CITES="1").stdout)
    assert opted.endswith("1 bibliography entries appear uncited in deliverables (e.g. forgotten1999)"), opted


@pytest.mark.parametrize("locale", LOCALES)
def test_a_wider_match_never_marks_a_different_entry_cited(tmp_path, locale):
    # Same surname, other year; a key that is only a prefix; an e-mail address.
    body = "A claim (Forgotten et al. 2000). See [@forgotten19]. Write to forgotten1999.x@example.org.\n"
    r = run(project(tmp_path, "Example, Alpha", body + "Also (Example 2001).\n"), locale)
    assert "forgotten1999" in pe_line(r.stdout), r.stdout


@pytest.mark.parametrize("locale", LOCALES)
def test_an_initial_does_not_mark_other_entries_cited(tmp_path, locale):
    root = project(tmp_path, "Example, Alpha", "A claim (Example, J. 2005). Also (Example 2001).\n")
    bib = root / "Projects" / "Case" / "references" / "bibliography.bib"
    bib.write_text(bib.read_text(encoding="utf-8") + entry("jumble2005", "Jumble, Rho", 2005), encoding="utf-8")
    line = pe_line(run(root, locale).stdout)
    assert "2 bibliography entries" in line and "jumble2005" in line, line


@pytest.mark.parametrize("locale", LOCALES)
def test_a_citing_file_under_a_pruned_directory_does_not_count(tmp_path, locale):
    root = project(tmp_path, "Deeper, Theta", "A claim (Somebody 1990).\n",
                   {".agentteams-backups/old/01-article.md": "A claim (Deeper 2001).\n",
                    "plans/p.md": "See [@target2001].\n", "node_modules/x/readme.md": "(Deeper 2001)\n"})
    line = pe_line(run(root, locale, CITATION_INTEGRITY_SUBDIR_CITES="1").stdout)
    assert "2 bibliography entries" in line and "target2001" in line, line


@pytest.mark.parametrize("locale", LOCALES)
def test_a_bare_handle_marks_only_the_entry_with_exactly_that_key(tmp_path, locale):
    r = run(project(tmp_path, "Example, Alpha", "Ask @forgotten about it. Also (Example 2001).\n"), locale)
    assert "forgotten1999" in pe_line(r.stdout), r.stdout


@pytest.mark.parametrize("locale", LOCALES)
def test_the_nobib_gate_keeps_its_narrow_matcher(tmp_path, locale):
    proj = tmp_path / "Projects" / "Bare"
    proj.mkdir(parents=True)
    (proj / "01-article.md").write_text("A claim (Example and Sample 2001).\n", encoding="utf-8")
    r = run(tmp_path, locale)
    assert r.returncode == 0 and "DEFECT[" not in r.stdout, r.stdout


EXPECTED_BLOCKING = [
    "DEFECT[DUP]      references/bibliography.bib: citation key defined more than once: 'dupkey2008'",
    "DEFECT[META]     references/bibliography.bib: entry 'notitle2009' missing required field(s): title ",
    "DEFECT[LINK]     references/bibliography.bib: entry 'nolink2010' has no source link — add a url (direct, "
    "a purchase link, or a descriptive URL e.g. RePEc/WorldCat) or a doi",
    'DEFECT[REFURL]   01-article.md: reference-list entry embeds no source URL: '
    '"Unlinked, Nu. 2010. An Invented Paper With No Link."',
    "DEFECT[NOBIB]    deliverables cite sources but no .bib was found (searched the project and references/*.bib) "
    "— add one or pass --bib PATH",
]


@pytest.mark.parametrize("locale", LOCALES)
def test_the_fixture_project_blocks_as_before_and_reports_only_true_advisories(locale):
    r = run(FIXTURE, locale)
    assert r.returncode == 1, r.stdout + r.stderr
    blocking = [ln[2:] for ln in r.stdout.splitlines() if re.match(r"^  DEFECT\[", ln)]
    assert blocking == EXPECTED_BLOCKING
    assert pe_line(r.stdout) == ("NEEDS-REVIEW[PE] 2 bibliography entries appear uncited in deliverables "
                                 "(e.g. deeper2005, uncited2007)")
    opted = run(FIXTURE, locale, CITATION_INTEGRITY_SUBDIR_CITES="1")
    assert [ln[2:] for ln in opted.stdout.splitlines() if re.match(r"^  DEFECT\[", ln)] == EXPECTED_BLOCKING
    assert pe_line(opted.stdout) == ("NEEDS-REVIEW[PE] 1 bibliography entries appear uncited in deliverables "
                                     "(e.g. uncited2007)")
