# Set for each release by devtools/prepare_release.py (see devtools/release.md). When
# develop has a VERSION that is not released yet, the Release workflow releases it.
_MAJOR = "7"
_MINOR = "2"
_PATCH = "0"
# Pre-release suffix, e.g. "rc1"; empty for a normal release. See
# https://semver.org/#is-v123-a-semantic-version for the semantics.
_SUFFIX = ""

VERSION_SHORT = f"{_MAJOR}.{_MINOR}"
VERSION = f"{_MAJOR}.{_MINOR}.{_PATCH}{_SUFFIX}"
