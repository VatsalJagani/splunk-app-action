"""
Prepares a release on a branch: sets the version, starts its CHANGELOG section and
updates the version in the docs' pinning example.

Usage:
    python3 devtools/prepare_release.py 7.3.0
    python3 devtools/prepare_release.py 8.0.0rc1

The Prepare release workflow (.github/workflows/prepare-release.yml) runs this and opens
the release PR. After that PR merges into develop, you run the Release workflow
(.github/workflows/release.yml), which tags it, publishes the GitHub release and moves
the major tag (e.g. v7). See devtools/release.md.

Uses only the Python standard library.
"""

import re
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = REPO_ROOT / "src" / "version.py"
CHANGELOG_FILE = REPO_ROOT / "CHANGELOG.md"
OVERVIEW_FILE = REPO_ROOT / "docs" / "source" / "overview.md"

REPO_URL = "https://github.com/VatsalJagani/splunk-app-action"
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)((?:a|b|rc)\d+)?$")


def parse_version(version: str) -> tuple[str, str, str, str]:
    match = VERSION_RE.match(version)
    if not match:
        raise SystemExit(f"'{version}' is not a version like 7.3.0 or 8.0.0rc1 (no leading 'v').")
    major, minor, patch, suffix = match.groups()
    return major, minor, patch, suffix or ""


def read_version(version_file: Path = VERSION_FILE) -> str:
    namespace: dict[str, object] = {}
    exec(version_file.read_text(encoding="utf-8"), namespace)
    return str(namespace["VERSION"])


def set_version(version: str, version_file: Path = VERSION_FILE) -> None:
    text = version_file.read_text(encoding="utf-8")
    for name, value in zip(
        ("_MAJOR", "_MINOR", "_PATCH", "_SUFFIX"), parse_version(version), strict=True
    ):
        text, count = re.subn(rf'^{name} = ".*"$', f'{name} = "{value}"', text, flags=re.M)
        if count != 1:
            raise SystemExit(f"Couldn't find '{name} = ...' in {version_file}")
    version_file.write_text(text, encoding="utf-8")


def add_changelog_section(
    version: str, changelog_file: Path = CHANGELOG_FILE, today: date | None = None
) -> bool:
    """Puts a heading for the new version under '## Unreleased', so the entries
    collected there become that release's notes. Returns False if it is already there."""
    lines = changelog_file.read_text(encoding="utf-8").splitlines(keepends=True)
    heading_prefix = f"## [v{version}]"
    if any(line.startswith(heading_prefix) for line in lines):
        return False
    unreleased = next((i for i, line in enumerate(lines) if line.startswith("## Unreleased")), -1)
    if unreleased < 0:
        raise SystemExit(f"Couldn't find the '## Unreleased' section in {changelog_file}")
    day = (today or date.today()).isoformat()
    heading = f"{heading_prefix}({REPO_URL}/releases/tag/v{version}) - {day}\n"
    lines[unreleased + 1 : unreleased + 1] = ["\n", heading]
    changelog_file.write_text("".join(lines), encoding="utf-8")
    return True


PINNING_HEADING = "### Pinning to a Commit SHA"
# A full release version like v7.2.0 or v8.0.0rc1, also at the end of a sentence, but
# not the start of a longer version (v7.2.0.1) or a bare major tag (v7).
RELEASE_TAG_RE = re.compile(r"\bv\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?(?![0-9A-Za-z]|\.[0-9])")


def update_pinning_example(new_version: str, overview_file: Path = OVERVIEW_FILE) -> int:
    """Points the docs' 'Pinning to a Commit SHA' example at the new release.
    Returns how many version strings changed."""
    text = overview_file.read_text(encoding="utf-8")
    start = text.find(PINNING_HEADING)
    if start < 0:
        raise SystemExit(f"Couldn't find '{PINNING_HEADING}' in {overview_file}")
    end = text.find("\n## ", start)
    end = len(text) if end < 0 else end
    section, count = RELEASE_TAG_RE.subn(f"v{new_version}", text[start:end])
    overview_file.write_text(text[:start] + section + text[end:], encoding="utf-8")
    return count


def _sort_key(version: str) -> tuple[int, int, int, int, str]:
    """Orders versions, with a pre-release (e.g. 8.0.0rc1) before its release."""
    major, minor, patch, suffix = parse_version(version)
    return int(major), int(minor), int(patch), 0 if suffix else 1, suffix


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    new_version = sys.argv[1]
    is_prerelease = parse_version(new_version)[3] != ""
    old_version = read_version()
    if _sort_key(new_version) <= _sort_key(old_version):
        raise SystemExit(f"{new_version} isn't newer than the current version, {old_version}.")

    set_version(new_version)
    print(f"src/version.py: {old_version} -> {new_version}")

    if add_changelog_section(new_version):
        print(f"CHANGELOG.md: added the v{new_version} heading under 'Unreleased'")
    else:
        print(f"CHANGELOG.md: the v{new_version} heading was already there")

    if is_prerelease:
        print("docs/source/overview.md: left as is (pre-releases aren't the pinning example)")
    else:
        count = update_pinning_example(new_version)
        print(f"docs/source/overview.md: pinning example now uses v{new_version} ({count} places)")


if __name__ == "__main__":
    main()
