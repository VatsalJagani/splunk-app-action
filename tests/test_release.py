"""Checks on the release setup (devtools/release.md).

The Release workflow, run by hand on develop, tags and publishes whatever version
src/version.py names, so these catch a release PR that would publish wrong notes or
docs, and keep devtools/prepare_release.py working.
"""

# pyright: reportAny=false
# pyright: reportExplicitAny=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false

import importlib.util
import re
import sys
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_prepare_release() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "prepare_release", REPO_ROOT / "devtools" / "prepare_release.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["prepare_release"] = module
    spec.loader.exec_module(module)
    return module


prepare_release = _load_prepare_release()

CURRENT_VERSION: str = prepare_release.read_version()


# --- The repo as it is: what the next Release run on develop would release ---


def test_version_is_valid() -> None:
    prepare_release.parse_version(CURRENT_VERSION)


def test_changelog_has_a_section_for_the_current_version() -> None:
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = f"## [v{CURRENT_VERSION}](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v{CURRENT_VERSION}) - "
    assert heading in changelog, (
        f"CHANGELOG.md has no section for v{CURRENT_VERSION}, so its release would have "
        "no notes. Run `make prepare-release VERSION=...` (see devtools/release.md)."
    )


def test_pinning_example_names_the_current_release() -> None:
    if prepare_release.parse_version(CURRENT_VERSION)[3]:
        pytest.skip("pre-releases aren't the pinning example")
    overview = (REPO_ROOT / "docs" / "source" / "overview.md").read_text(encoding="utf-8")
    section = overview[overview.index(prepare_release.PINNING_HEADING) :]
    section = section[: section.find("\n## ")]
    versions = set(prepare_release.RELEASE_TAG_RE.findall(section))
    assert versions == {f"v{CURRENT_VERSION}"}


def test_release_workflow_runs_only_by_hand_and_moves_the_major_tag() -> None:
    workflow: dict[Any, Any] = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    )
    # PyYAML reads the bare key `on` as the boolean True.
    triggers = workflow.get("on", workflow.get(True))
    # Only when started from the Actions tab, so ordinary merges don't start a run.
    assert isinstance(triggers, dict)
    assert list(triggers) == ["workflow_dispatch"]
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["release"]
    assert job["permissions"] == {"contents": "write"}
    run_steps = "\n".join(step.get("run", "") for step in job["steps"])
    assert '"$GITHUB_REF_NAME" != "$BASE"' in run_steps  # refuses other branches
    assert "uv run pytest" in run_steps
    assert "devtools/release_notes.py" in run_steps
    assert "gh release create" in run_steps
    assert "refs/tags/${MAJOR}" in run_steps


# --- devtools/prepare_release.py ---


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("7.3.0", ("7", "3", "0", "")),
        ("10.0.12", ("10", "0", "12", "")),
        ("8.0.0rc1", ("8", "0", "0", "rc1")),
        ("8.0.0b2", ("8", "0", "0", "b2")),
    ],
)
def test_parse_version(version: str, expected: tuple[str, str, str, str]) -> None:
    assert prepare_release.parse_version(version) == expected


@pytest.mark.parametrize("version", ["v7.3.0", "7.3", "7.3.0.1", "7.3.0-rc1", "7.3.0rc"])
def test_parse_version_rejects(version: str) -> None:
    with pytest.raises(SystemExit):
        prepare_release.parse_version(version)


def test_set_version(tmp_path: Path) -> None:
    version_file = tmp_path / "version.py"
    version_file.write_text(
        (REPO_ROOT / "src" / "version.py").read_text(encoding="utf-8"), encoding="utf-8"
    )
    prepare_release.set_version("8.1.2rc3", version_file)
    assert prepare_release.read_version(version_file) == "8.1.2rc3"
    prepare_release.set_version("8.1.2", version_file)
    assert prepare_release.read_version(version_file) == "8.1.2"


def test_add_changelog_section(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(
        "# Changelog\n\n## Unreleased\n\n### Fixed\n\n* **Thing** - Fixed. (#1)\n\n"
        "## [v7.2.0](https://example.com) - 2026-12-08\n",
        encoding="utf-8",
    )
    assert prepare_release.add_changelog_section("7.3.0", changelog, date(2027, 1, 5))
    text = changelog.read_text(encoding="utf-8")
    assert text == (
        "# Changelog\n\n## Unreleased\n\n"
        "## [v7.3.0](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v7.3.0)"
        " - 2027-01-05\n\n### Fixed\n\n* **Thing** - Fixed. (#1)\n\n"
        "## [v7.2.0](https://example.com) - 2026-12-08\n"
    )
    # Running it again changes nothing.
    assert not prepare_release.add_changelog_section("7.3.0", changelog, date(2027, 1, 6))
    assert changelog.read_text(encoding="utf-8") == text


def test_add_changelog_section_needs_unreleased(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("# Changelog\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        prepare_release.add_changelog_section("7.3.0", changelog)


def test_update_pinning_example_only_changes_its_section(tmp_path: Path) -> None:
    overview = tmp_path / "overview.md"
    overview.write_text(
        "## Before\n\nSince v7.1.0, see v7.2.0.\n\n"
        "### Pinning to a Commit SHA\n\n"
        "- uses: x@<SHA of v7.2.0> # v7.2.0\n"
        "`git ls-remote x 'refs/tags/v7.2.0^{}'`, `git rev-parse v7.2.0^{commit}`, "
        "or `@v7`, v7.2.0.\n\n"
        "## After\n\nSince v7.2.0.\n",
        encoding="utf-8",
    )
    assert prepare_release.update_pinning_example("7.3.0", overview) == 5
    text = overview.read_text(encoding="utf-8")
    assert "Since v7.1.0, see v7.2.0." in text
    assert "## After\n\nSince v7.2.0.\n" in text
    section = text[text.index("### Pinning") : text.index("## After")]
    assert "v7.2.0" not in section
    assert section.count("v7.3.0") == 5
    assert "`@v7`" in section


def test_main_prepares_a_release(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    version_file = tmp_path / "version.py"
    changelog = tmp_path / "CHANGELOG.md"
    overview = tmp_path / "overview.md"
    version_file.write_text(
        (REPO_ROOT / "src" / "version.py").read_text(encoding="utf-8"), encoding="utf-8"
    )
    changelog.write_text("## Unreleased\n\n### Fixed\n\n* **X** - Y.\n", encoding="utf-8")
    overview.write_text(
        f"### Pinning to a Commit SHA\n\nx@sha # v{CURRENT_VERSION}\n", encoding="utf-8"
    )
    monkeypatch.setattr(prepare_release, "VERSION_FILE", version_file)
    monkeypatch.setattr(prepare_release, "CHANGELOG_FILE", changelog)
    monkeypatch.setattr(prepare_release, "OVERVIEW_FILE", overview)
    # The defaults were bound when the functions were defined, so patch those too.
    monkeypatch.setattr(prepare_release.read_version, "__defaults__", (version_file,))
    monkeypatch.setattr(prepare_release.set_version, "__defaults__", (version_file,))
    monkeypatch.setattr(prepare_release.add_changelog_section, "__defaults__", (changelog, None))
    monkeypatch.setattr(prepare_release.update_pinning_example, "__defaults__", (overview,))
    monkeypatch.setattr(sys, "argv", ["prepare_release.py", "99.0.0"])

    prepare_release.main()

    assert prepare_release.read_version(version_file) == "99.0.0"
    assert re.search(r"^## \[v99\.0\.0\]\(.+\) - \d{4}-\d{2}-\d{2}$", changelog.read_text(), re.M)
    assert "# v99.0.0" in overview.read_text()


@pytest.mark.parametrize("version", ["7.2.0", "7.1.9", "7.2.0rc1"])
def test_main_refuses_a_version_that_is_not_newer(
    version: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    version_file = tmp_path / "version.py"
    version_file.write_text(
        (REPO_ROOT / "src" / "version.py").read_text(encoding="utf-8"), encoding="utf-8"
    )
    prepare_release.set_version("7.2.0", version_file)
    monkeypatch.setattr(prepare_release.read_version, "__defaults__", (version_file,))
    monkeypatch.setattr(sys, "argv", ["prepare_release.py", version])

    with pytest.raises(SystemExit, match="isn't newer than the current version, 7.2.0"):
        prepare_release.main()
    assert prepare_release.read_version(version_file) == "7.2.0"
