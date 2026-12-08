# Set by hand for each release (see devtools/release.md). devtools/prepare_changelog.py
# and devtools/create_tag.sh read VERSION to name the CHANGELOG section and the tag.
_MAJOR = "7"
_MINOR = "2"
_PATCH = "0"
# Pre-release suffix, e.g. "rc1"; empty for a normal release. See
# https://semver.org/#is-v123-a-semantic-version for the semantics.
_SUFFIX = ""

VERSION_SHORT = f"{_MAJOR}.{_MINOR}"
VERSION = f"{_MAJOR}.{_MINOR}.{_PATCH}{_SUFFIX}"
