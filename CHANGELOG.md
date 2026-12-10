# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

* **UCC Additional Packaging - splunk-sdk Version Checks** - The build now fails if the generated input wrapper still reads `_input_definition`, and warns when an input handler file reads `_input_definition` or when the add-on bundles a splunk-sdk major version other than 2.x or 3.x. On Github Actions the warnings show as annotations on the run. The docs list the tested splunk-sdk versions, and a new test runs the generated wrapper with real splunk-sdk 2.0.2, 2.1.1 and 3.0.2 for both the input run and validation.

### Fixed

* **UCC Additional Packaging - `stream_events` Session Key Source** - The generated input wrapper read the session key from `self._input_definition`, which splunk-sdk 3.x no longer sets, so on splunk-sdk 3.x every run of the input failed with `AttributeError`. It now reads it from the `inputs` passed to `stream_events`, which works with splunk-sdk 2.x and 3.x. Add-ons get the fix through the `ucc_additional_packaging` utility's update PR, or by updating their `additional_packaging.py` and rebuilding.

### Developer & Internal Changes

* **Automated Releases** - A release is now one PR: `make prepare-release VERSION=x.y.z` sets the version, turns the Unreleased CHANGELOG entries into that version's section and updates the docs' pinning example. After the PR merges into `develop`, the new Release workflow, run by hand from the Actions tab, runs the tests, tags `vX.Y.Z`, publishes its GitHub release with its CHANGELOG section and moves the major tag (`v7`) to it. Each step runs only if it isn't done yet, so a re-run finishes a release that failed halfway, and it refuses a version older than the newest release. Before, tags were created and pushed by hand, and a GitHub release was only made for major tags like `v7`. The workflow uses `gh release create`, so it no longer needs `softprops/action-gh-release`. Replaces `devtools/prepare_changelog.py` and `devtools/create_tag.sh` (and `make create-tag`); see `devtools/release.md`. (#140)
* **Prepare Release Workflow** - The release PR is now opened by the Prepare release workflow, run by hand from the Actions tab with the new version, instead of `make prepare-release` on your machine. It also lists the Dependabot PRs merged since the last release, to add to the notes, and starts the unit and integration tests on the release branch. `devtools/prepare_release.py` now refuses a version that isn't newer than the current one; see `devtools/release.md`.

## [v7.2.0](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v7.2.0) - 2026-12-08

### Fixed

* **UCC Builds** - `use_ucc_gen: true` builds could fail with "splunktaucclib ... not found": UCC 6.6.0 upgrades `pip` while it runs, and newer `pip` broke its `pip show` check. The action now uses `splunk-add-on-ucc-framework` `6.6.1`, which fixes this. (#132)
* **Local App-Inspect** - `local_app_inspect: true` now runs `splunk-appinspect` `4.4.0` (was `4.3.1`), with `python-magic` `0.4.27` (was `0.4.24`). The old exact `python-magic` pin is replaced by `>=0.4.27`, so the two can be updated together. (#135)

### Changed

* **Action Dependencies** - `action.yml` now uses `astral-sh/setup-uv` `v10.4.2` (was `v10.0.1`) and `actions/upload-artifact` `v7.0.2` (was `v7.0.1`), pinned by commit SHA. (#131, #136)

### Documentation

* **Version Pinning Guidance** - README and docs examples now use `@v7` (were `@v6`). Added a "Pinning to a Commit SHA" section to `docs/source/overview.md`, linked from the README, recommending pinning `uses:` to a full commit SHA instead of a movable tag. (#124) Its example now names `v7.2.0` and shows how to get a release's commit SHA; it used to pin the `v7.1.1` tag object's SHA, which is not a commit. (#139)
* **Python Dependency Manager Cleanup** - Documented that `.dist-info` directories are removed by the Python Dependency Manager's cleanup. (#124)
* **Troubleshooting** - Added an entry for `check_aarch64_compatibility` App-Inspect failures caused by platform-specific compiled extensions, pointing to `is_remove_not_allowed_executables_from_lib`. (#124)
* **Example Workflows** - Examples now use the current major versions of other actions: `actions/checkout@v7` (was `v5`), `actions/upload-artifact@v7` (was `v6`), `softprops/action-gh-release@v3` (was `v1`) and `actions/github-script@v9` (was `v7`). The supported-runners lists in the README and docs now say only `ubuntu-latest` is tested in this repo's CI, and drop `ubuntu-20.04`, which GitHub has retired. (#139)

### Developer & Internal Changes

* **Safer Merges** - The integration tests now run on every PR into `develop` (before, only after a merge) and test the action in the PR itself (`uses: ./`) instead of the published `@develop` action, so a broken change fails on its PR. The Splunkbase API tests are skipped on Dependabot and fork PRs, which can't read repository secrets. Superseded PR runs are cancelled, but runs on `develop` are no longer cancelled by the next merge. The CHANGELOG check no longer fails every Dependabot PR. New `tests/test_workflows.py` checks that the workflows and `action.yml` parse, that third-party actions stay pinned to commit SHAs, that the integration tests keep testing the local action, that every integration job counts in the summary, and that every `action.yml` input reaches the Python code. (#138)
* **CI Hardening** - `reusable-integration-test.yml` passes inputs and step outputs to its shell steps through environment variables instead of `${{ }}` expansion inside `run:` blocks, so a value with quotes or `$(...)` can't run as shell code. `test-integration.yml` uses a read-only token instead of `contents`/`pull-requests`/`issues`/`checks` write (the integration tests never open PRs), `changelog_check.yml` gets an explicit read-only token, every `actions/checkout` in the workflows sets `persist-credentials: false`, and `release.yml` no longer restores the shared `setup-uv` cache into the release build. Findings from `zizmor`. (#134)
* **Dependabot** - Dependabot's weekly Python update had been failing because of the exact `python-magic==0.4.24` pin; the pin and its Dependabot ignore rule are gone. (#135)
* **Workflow Actions** - `softprops/action-gh-release` `v3.0.3` → `v3.0.5` and `astral-sh/setup-uv` `v10.0.1` → `v10.4.2` in the release and test workflows. (#131, #136)
* **Python Dependencies** - Dev tools: `pytest` `9.1.1` → `9.2.0`, `ruff` `0.16.6` → `0.17.6`, `basedpyright` `1.40.0` → `1.40.2`, `sphinx` `9.1.0` → `9.2.0`, `sphinx-autodoc-typehints` `3.13.5` → `3.17.8`, `myst-parser` `5.1.0` → `5.2.0`. Runtime: `pip` `26.2.1` → `26.3` in the action's own environment (no user-visible effect, since UCC builds upgrade `pip` themselves). Refreshed `uv.lock`. (#132, #133, #137)

## [v7.1.1](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v7.1.1) - 2026-09-11

### Developer & Internal Changes

* **CI** - Bumped `astral-sh/setup-uv` from `v9.0.0` to `v10.0.1` and refreshed `softprops/action-gh-release`'s pinned commit SHA (both `v3`) across `action.yml`, `test.yml`, and `release.yml`.
* **Dependency Updates** - Bumped `ruff` (`0.15.22` → `0.16.6`), `basedpyright` (`1.39.9` → `1.40.0`), `pip` (`26.1.2` → `26.2.1`), `github-action-toolkit` (`0.9.0` → `0.10.0`), `splunk-add-on-ucc-framework` (`6.5.2` → `6.6.0`), `splunk-appinspect` (`4.2.1` → `4.3.1`), `sphinx-autodoc-typehints` (`3.13.0` → `3.13.5`), and `sphinxcontrib-mermaid` (`2.1.0` → `2.1.1`), and refreshed `uv.lock`.

## [v7.1.0](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v7.1.0) - 2026-07-23

### Developer & Internal Changes

* **Dependency Updates** - Bumped `splunk-appinspect` (`>=4.2.1`), `sphinx-autodoc-typehints` (`>=3.13.0`), and `sphinxcontrib-mermaid` (`>=2.1.0`) floors to their latest versions, and refreshed `uv.lock` to the latest compatible transitive dependencies (`certifi`, `gitpython`, `soupsieve`, `sphinx-autodoc-typehints`, `sphinxcontrib-mermaid`, `websockets`). `python-magic` stays pinned to `==0.4.24` because `splunk-appinspect 4.2.1` hard-requires exactly that version.
* **CI** - Bumped `astral-sh/setup-uv` from `v5` to `v9.0.0` (this action no longer publishes a short `v9` major tag, so the full version is pinned).
* **Supply-chain Hardening** - Pinned all external Github Actions (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`, `softprops/action-gh-release`, `VatsalJagani/pytest-cov-action`) to full commit SHAs with a `# <version>` comment across the workflows and `action.yml`, per Github's recommended hardening. Also aligned `action.yml`'s `setup-uv` reference (was still `v5`) to `v9.0.0`. Dependabot's `github-actions` ecosystem keeps the SHAs and version comments up to date automatically, so no config change was needed. Self-references (`VatsalJagani/splunk-app-action@develop`) and local reusable-workflow calls are intentionally left unpinned.
* **Dependabot** - Switched the Python ecosystem from `pip` to the native `uv` ecosystem (correctly updates `uv.lock` for this uv-managed project), moved to a weekly schedule, and grouped updates per ecosystem with PR limits. Added an `ignore` rule for `python-magic`, which is hard-pinned to `==0.4.24` by `splunk-appinspect 4.2.1`; without it Dependabot repeatedly failed the update job with a `dependency_file_not_resolvable` error trying to bump `python-magic`.

## [v7](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v7) - 2026-07-19

> ⚠️ **Upgrade note (next major tag, `v7`):** Only upgrade to the latest major tag if your app already supports Python 3.13 on Splunk and has `python.version = latest` set in every Python-related conf file (e.g. `inputs.conf`, `commands.conf`, `restmap.conf`, `alert_actions.conf`). This release changes the `splunk_python_version` default from `3.9` to `3.13`. If your app is not yet ready for Python 3.13, stay on `v6` or explicitly pass `splunk_python_version: "3.9"`.

### Changed
* **`splunk_python_version` Input** - Default value of the input for the Python Dependency Manager that controls which Python version is changed from `3.9` to `3.13` since Splunk is asking App developers to support 3.13 Python version.

### Developer & Internal Changes

* **Dependency Updates** - Updated all main and dev dependencies to their latest compatible versions (including `splunk-add-on-ucc-framework`, `splunk-appinspect`, `requests`, `pip`, `ruff`, `pytest`, `basedpyright`, and Sphinx tooling) and refreshed `uv.lock`. Github action dependacies update.
* **Deprecation Cleanup** - Replaced deprecated `os.system` / `os.popen` calls with `subprocess.run` (surfaced by the newer `basedpyright`) in `src/app_build_generate.py` and `devtools/release_notes.py`.


## [v6.1.2](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6.1.2) - 2026-05-20

### Fixed

* **`is_remove_not_allowed_executables_from_lib` for Python Dependency Manager** - This input now also applies when using `python_requirements_file`. Previously it only worked for UCC builds. Use this to strip platform-specific compiled extensions (e.g. `charset-normalizer` `.so` files) that cause App Inspect `check_aarch64_compatibility` failures.

## [v6.1.1](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6.1.1) - 2026-05-20

### Fixed

* **UCC Build - `.python-version` Removal** - `.python-version` is now removed from the build for all build types (UCC, Python dependency manager, and standard). Previously it was only removed by the Python Dependency Manager, so UCC add-ons that place `.python-version` inside `package/` (so Dependabot can read it) would have it copied into the ucc-gen output and fail App Inspect with `check_that_extracted_splunk_app_does_not_contain_prohibited_directories_or_files`.

## [v6.1.0](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6.1.0) - 2026-05-19

### Added

* **`splunk_python_version` Input** - New input for the Python Dependency Manager that controls which Python version is targeted when installing dependencies. Defaults to `3.9` (Splunk's current default runtime). Pass a different version (e.g., `"3.13"`) if your Splunk platform uses a newer Python. This ensures installed packages are resolved against the correct Python version and prevents installing incompatible library versions.
* **`.python-version` Auto-Exclusion** - The Python Dependency Manager now automatically removes `.python-version` from the app build. This file can be placed in the app directory to constrain Github Dependabot to Python-version-compatible package suggestions, without it ending up in the final Splunk package.

### Fixed

* **Python Dependency Manager - uv Artifact Cleanup** - The `.lock` file and `bin/` directory created by `uv pip install --target` are now removed from the build. These are not needed at Splunk runtime and caused Splunk App Inspect failures (`check_that_extracted_splunk_app_does_not_contain_prohibited_directories_or_files`). The `bin/` directory is only removed if all files within it are console entry point scripts (identified by shebang `#!`); if any non-script file, subdirectory, or symlink/special file is found, the directory is preserved and a warning is logged.

## [v6.0.2](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6.0.2) - 2026-04-24

### Fixed

* **UCC Additional Packaging - Handler Signature** - Generated `<input>_handler.py` now includes `session_key: str` as the first parameter in both `validate_input` and `stream_events`, making the session key available without requiring access to internal script attributes.
* **UCC Additional Packaging - Regex Robustness** - Regex patterns for `validate_input` and `stream_events` replacement are now non-greedy, preventing incorrect matches when multiple methods are present. Each substitution now raises `RuntimeError` if the pattern does not match, surfacing UCC output format changes instead of silently producing a broken file.
* **UCC Additional Packaging - `validate_input` Session Key Source** - Fixed incorrect use of `self._input_definition.metadata['session_key']` inside `validate_input`; now correctly uses `definition.metadata['session_key']`.

## [v6.0.1](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6.0.1) - 2026-04-18

### Fixed

* **`setup-uv@v5` Compatibility** - Removed `python-version` from `astral-sh/setup-uv@v5` step to prevent venv activation failure in composite action context. Python 3.12 is now explicitly installed in a separate step scoped to the action's own directory.
* **Duplicate Utility PR** - Utility PR creation is now skipped when the remote branch already exists (same content hash), preventing a non-fast-forward `git push` failure on repeated workflow runs.
* **Python Dependency Manager Metadata Cleanup** - `.dist-info` directories created by `pip install --target` are now removed from `lib/` after installation. These pip metadata directories are not needed at Splunk runtime and unnecessarily bloat the app package.

### Developer & Internal Changes

* Bumped `softprops/action-gh-release` from v2 to v3 (Node 20 → Node 24 runtime) in `release.yml`.
* Bumped `VatsalJagani/pytest-cov-action` from v1.3 to v1.4 in `test.yml`.
* Bumped `actions/upload-artifact` from v6 to v7 in `action.yml`.
* Applied `setup-uv@v5` fix to `release.yml` and `test.yml` as well.

## [v6](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v6) - 2026-04-06

### Changed

* **AppInspect Warning Status** - AppInspect checks now return "Warning" status when warnings exist but no errors/failures, enabling `fail_on: warnings` to work correctly.
* **UCC Additional Packaging** - Reduced manual code writing for UCC-based Add-on input handlers.
* **Build Logging** - Improved debugging logs during app build generation.
* **Job Summary** - Added Warning emoji (`⚠️`), distinct Exception emoji (`💥`), and `fail_on` mode display in AppInspect results table.
* **Actionable Error Messages** - Improved error messages for missing Splunkbase credentials, dependency installation failures, and unsupported utilities with specific guidance.

### Added

* **`is_remove_not_allowed_executables_from_lib` Input** - Controls removal of executable/shared-library files from UCC-generated `lib/` before packaging (default: `false`). Set to `true` for stricter AppInspect compliance.
* **Troubleshooting** - Added entry for common first-time user issue when `is_app_inspect_check` defaults to `true` without credentials.

### Removed

* **`splunk_python_sdk` Utility** - Removed the deprecated Splunk Python SDK utility and its inputs (`splunk_python_sdk_install_path`, `is_remove_pyc_from_splunklib_dir`). Use the Python Dependency Manager (`python_requirements_file`) with `splunk-sdk` in your requirements.txt instead.

### Fixed

* **UCC Utility Paths** - Fixed file/folder path resolution when running UCC-based utilities.
* **UCC Build Detection** - Fixed silent build generation failure when app folder name matches app package ID.
* **Action Failure Handling** - Missing inputs and utility failures now correctly fail the Github workflow.
* **Python Dependency Manager** - Fixed path construction bug where dependencies were installed into the original checkout instead of the build copy.
* **Context Manager Safety** - Fixed `keep_working_dir_unchanged` missing `try/finally`, which could leave the process in the wrong directory after an exception.
* **Shell Injection Prevention** - Replaced `os.system()` calls with `shutil.move()` and `subprocess.run()` to prevent potential shell injection via user-controlled `app.conf` values.
* **File Handle Leak** - Fixed unclosed file handle during AppInspect API submission.
* **Thread Error Handling** - AppInspect thread exceptions now properly set "Error" status instead of leaving stale "Running" status.
* **Documentation** - Fixed YAML indentation in examples, version references, duplicate sections, expression delimiters, and `upload-artifact` references.

### Developer & Internal Changes

* Extracted `AppInfo.publish()` from constructor to separate object creation from CI side effects.
* Made `BaseUtility` an ABC with `@abstractmethod` for `implement_utility`.
* Added `usedforsecurity=False` to `hashlib.md5()` for FIPS compliance.
* Removed dead code: unused constants, dead fields, prohibited `if __name__` block, stray `print()`.
* Improved CI: expanded changelog check scope, added concurrency group, reduced `fetch-depth`, removed redundant steps.
* Fixed `devtools/lint.py` DOC_PATHS to use correct `devtools/` prefix.
* Added ~30 unit tests covering mutual exclusivity validation, duplicate stanza handling, and previously untested modules.
* Added integration tests for error cases (missing `app.conf`, invalid `app_dir`) and `fail_on=warnings` behavior.
* Fixed integration test validation to accept "Warning" as a non-failing status alongside "Passed".


## [v5](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v5) - 2025-11-19

### Upgrade Notes

- **`my_github_token` No Longer Required for App Utilities** - The action now uses the workflow's automatic `GITHUB_TOKEN` by default
  - **Breaking Change:** The `my_github_token` input is now optional - you can omit it entirely
  - **Required:** Grant repository-wide permissions for the action to create branches and pull requests:
    1. Go to Repository Settings → Actions → General
    2. Scroll to "Workflow permissions"
    3. Select "Read and write permissions"
    4. Check "Allow GitHub Actions to create and approve pull requests"
  - **Alternative:** Continue using `my_github_token` with a Personal Access Token (PAT) for cross-repo permissions or explicit token management
  - **Migration:** Remove `my_github_token: ${{ secrets.MY_GITHUB_TOKEN }}` from your workflow and configure repository permissions
  - **Note:** Workflow-level `permissions:` blocks do not work for composite actions
  - See updated examples in documentation for the new simplified configuration

- **Migrate from `splunk_python_sdk` utility** - Consider migrating to the new `python_requirements_file` feature for better dependency management.

### Deprecated

- **Splunk Python SDK Utility (`splunk_python_sdk`)** - Deprecated and will be removed in v6
  - Users should migrate to the new Python Dependency Manager feature
  - Allows installing splunklib and other libraries without copying them into the repository
  - Deprecation warning is now displayed when using this utility

### Added

- **App Inspect Inline Annotations** - AppInspect results now appear as inline annotations in the Files Changed tab - no configuration needed!
  - App-inspect failures and errors now appear as inline annotations on PR as comments, so you can act very fast.
  - Annotations work automatically with no additional configuration required.
  - Note: Annotations are published for app-inspect only, not for cloud-inspect or ssai-inspect.
  - Annotation titles now include group name: `"App-Inspect: <Group Name> : <Check Name>"`
  - Example: `"App-Inspect: Check Alert Actions Config : Check For Payload Format"`

- **Flexible Failure Modes** - Control workflow failure based on AppInspect results
  - New `fail_on` input to control failure behavior (default: "errors")
  - Options:
    - `"errors"` - Fail only on errors and failures (default behavior)
    - `"warnings"` - Fail on warnings, errors, or failures (strict quality enforcement)
    - `"none"` - Never fail based on AppInspect results (informational mode)
  - Allows gradual adoption of AppInspect checks without breaking builds
  - Useful for collecting metrics while fixing existing issues

- **Local App-Inspect Support** - New input parameter `local_app_inspect`
  - Enables local Splunk App Inspect validation using the splunk-appinspect Python library
  - Provides faster validation without requiring Splunkbase credentials
  - May not be as up-to-date as the Splunkbase API
  - Default is `false`

- **Github Action Summaries** - Comprehensive build summary displayed in GitHub Actions UI
  - Automatically generates a job summary with build metadata and AppInspect results
  - Displays build information table with app package ID, version, build number, and artifact paths
  - Shows AppInspect results table with status indicators and emoji for easy visualization (✅ Passed, ❌ Failure, ⏭️ Skipped, etc.)
  - Includes direct link to download workflow artifacts

- **Enhanced Action Outputs** - New output variables for better workflow integration
  - `build_path` - Full path to the generated build artifact (.tgz file)
  - `artifact_name` - Name of the generated build artifact (e.g., my_app_1.0.0_1.tgz)
  - `app_package_id` - The Splunk app package ID extracted from app.conf or globalConfig.json
  - `app_version` - The app version number extracted from app.conf or globalConfig.json
  - `app_build_number` - The app build number extracted from app.conf
  - `app_inspect_status` - Status of app-inspect check (Passed, Failure, Error, Timed-out, Exception, Skipped, or Not Run)
  - `cloud_inspect_status` - Status of cloud-inspect check (Passed, Failure, Error, Timed-out, Exception, Skipped, or Not Run)
  - `ssai_inspect_status` - Status of SSAI-inspect check (Passed, Failure, Error, Timed-out, Exception, Skipped, or Not Run)
  - These outputs can be used in subsequent workflow steps for custom processing, release automation, or artifact management

- **Python Dependency Manager** - New feature for managing Python dependencies from requirements.txt
  - New input parameter `python_requirements_file` to specify the path to requirements.txt file (relative to app_dir)
  - Dependencies are installed in the same directory as the requirements file (e.g., `lib/requirements.txt` → installs to `lib/`)
  - If requirements file is in app root, automatically creates and uses `lib/` subdirectory
  - Cleans the target directory before installation to ensure clean state
  - Removes requirements.txt file from the final build package
  - Enables use of GitHub Dependabot for automatic dependency updates
  - Keeps repository clean by managing dependencies at build time instead of committing third-party code
  - Automatically cleans up `.pyc` files and `__pycache__` directories
  - Mutually exclusive with UCC-Gen and Splunk-Python-SDK utility to prevent conflicts
  - Can replicate splunk-python-sdk installation functionality by using `splunk-sdk` in requirements.txt

- **Enhanced Documentation**
  - Moved comprehensive documentation from README to dedicated Read the Docs site
  - Enhanced `overview.md` with comprehensive introduction explaining action purpose, key features, and capabilities
  - Significantly expanded `troubleshooting.md` with 10+ additional issue scenarios
  - Rewrote `CONTRIBUTING.md` with detailed contribution workflow, development setup steps, coding standards, and testing guidelines
  - Added explicit OS support documentation (ubuntu-latest, ubuntu-22.04, ubuntu-20.04)
  - Added comprehensive artifact naming documentation.


### Changed

- **Simplified Authentication for App Utilities** - `my_github_token` is now optional
  - The action automatically uses the workflow's built-in `GITHUB_TOKEN` when `my_github_token` is not provided
  - Users must configure repository-wide permissions for automatic token usage (workflow-level `permissions:` blocks do not work for composite actions)
  - Personal Access Tokens (PAT) via `my_github_token` are still supported for advanced use cases
  - Simplifies workflow configuration - no need to create and manage custom GitHub tokens for basic usage

- **Utility PR Title Improvement** - Automatically generated PRs now contains more human readable PR titles instead of file hash as PR title.

- **Logging Improvements**
  - GitHub action now generates more readable logs
  - Log groups allow expanding/collapsing details as needed
  - Emojis used in important logs for easy distinction

- **Build Feature Validation** - Added validation to ensure only one build feature is used at a time
  - Users can now only use ONE of: UCC-Gen, Python-Dependency-Management, or Splunk-Python-SDK utility
  - Workflow will fail with clear error message if multiple features are enabled
  - Prevents conflicting dependency management approaches

### Fixed

- **AppInspect Artifact Upload** - Upload conditions now properly check if app-inspect is enabled
  - App-inspect reports artifact only uploads when `is_app_inspect_check` is true
  - Prevents unnecessary upload attempts when app-inspect is disabled and showing warnings

- **Utility Error Handling** - Adding Utility Errors are now handled gracefully
  - If one utility fails, rest of the utilities continue to operate normally

- **Splunk Python SDK Cleanup** - Properly cleans up old package metadata files
  - Removes `.dist-info` and `.egg-info` directories after upgrading splunklib to a new version
  - Prevents accumulation of outdated files
  - Includes cleanup of old versions of splunk-sdk's dependencies (e.g., `deprecation`, `packaging`)

- **Various Build Process Fixes** - Fixed app build process issues and file handling problems

### Developer & Internal Changes

- **AppInspect Architecture** - Introduced `BaseAppInspect` abstract class, eliminating ~200 lines of code duplication and standardizing JSON-first approach with centralized HTML conversion

- **Dependency Updates** - Upgraded 12 dependencies including `basedpyright` (1.31.7→1.33.0), `github-action-toolkit` (0.7.0→0.8.0), `rich` (8.4.2→9.0.0), `ruff` (0.14.1→0.14.4), `splunk-appinspect` (4.0.2→4.1.0)

- **Code Quality** - Added comprehensive docstrings, improved formatting/type-checking across codebase, enhanced working directory and dependency handling

- **Project Infrastructure** - Added AI agent instructions, improved CI/CD workflows (`changelog_check.yml`, `test.yml`, `release.yml`), added `CONTRIBUTING.md`, issue templates, Dependabot, and developer tools (`lint.py`, `prepare_changelog.py`, etc.)

- **Refactoring** - Migrated to `github-action-toolkit` (removed `git_manager.py`, `github_action_utils.py`), replaced `GlobalVariables` with `SavedPaths`/`AppInfo` classes, reorganized file/folder hash functions, improved test infrastructure


## [v4.1](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v4.1) - 2024-04-09

### Added

- `splunk_python_sdk_install_path` parameter for `splunk_python_sdk` utility. Default is `bin`, but now user-configurable.
- Automatic removal of `.pyc` files and `__pycache__` directories from the `splunk_python_sdk` folder to keep them out of Pull Requests. Can be disabled via `is_remove_pyc_from_splunklib_dir` parameter.


## [v4](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v4) - 2024-03-17

### Changed
- User-defined shell commands now run in the context of the app's root directory instead of the repository root.
- Default value of `to_make_permission_changes` is now `false`.

### Added
- Automatic file permission changes now also include `.msi`, `.exe`, `.cmd`, `.bat` files (in addition to `.sh`).

### Removed
- Input parameters `is_generate_build` and `app_build_path`.

### Upgrade Notes

* User-defined commands now run from app directory context:

Before:

```yaml
env:
  SPLUNK_APP_ACTION_1: "rm -rf my_app/extra_test_folder"
  SPLUNK_APP_ACTION_2: "cat 'abc,123' >> my_app/lookups/my_custom_lookup.csv"
with:
  app_dir: "my_app"
```

After:

```yaml
env:
  SPLUNK_APP_ACTION_1: "rm -rf extra_test_folder"
  SPLUNK_APP_ACTION_2: "cat 'abc,123' >> lookups/my_custom_lookup.csv"
with:
  app_dir: "my_app"
```

- Permission changes must now be explicitly enabled:
    - Set `to_make_permission_changes`: true in the workflow if required.

- Deprecated Parameters:
    - `is_generate_build` and `app_build_path` must be removed or updated in your workflow configuration.


## [v3](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v3) - 2024-02-19

### Added

- use_ucc_gen parameter for supporting UCC build Add-ons via `ucc-gen build` command.
- Utility: `ucc_additional_packaging` for Python input handler structure generation.
- Auto-detection of App Package ID, App Version, and App Build number.
- Improved build naming convention for Apps and Add-ons.
- Utilities run on the current branch for better support and cleaner codebase.
- Automatic cleanup of unwanted files from the build to pass App Inspect checks.

## [v2](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v2) - 2023-10-11

### Added

- Automatic file permission fix to resolve App Inspect failures.

- Utilities:

    - whats_in_the_app: App content info added to README.md.
    - logger: Adds logger and props.conf entries.
    - splunk_python_sdk: Auto-upgrades Splunklib Python SDK.
    - common_js_utilities: Adds common JavaScript utilities.

## [v1](https://github.com/VatsalJagani/splunk-app-action/releases/tag/v1) - 2022-11-09

### Added

- Initial release of the GitHub Action for Splunk Apps.
- Generates builds for Splunk Apps and Add-ons.
- Automatically runs Splunk App Inspect on builds.
