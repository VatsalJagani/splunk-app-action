# Release Process

A release is one PR. Once it merges into `develop`, the
[Release workflow](../.github/workflows/release.yml) does the rest by itself.

| Step | Who |
| --- | --- |
| Add a CHANGELOG entry in each PR | The PR's author (the CHANGELOG Check enforces it, except for Dependabot) |
| Choose the version and open the release PR | You, with `make prepare-release` |
| Run the tests on the release commit | Release workflow |
| Tag `vX.Y.Z` and publish the GitHub release with its notes | Release workflow |
| Move the major tag (e.g. `v7`) to the new release | Release workflow |
| List the release on GitHub Marketplace | You, one checkbox (GitHub only offers it in the release form) |


## In every PR

Add an entry under `## Unreleased` in `CHANGELOG.md`, in the format
`* **Name** - Description (#PR)`, under a `### Added`, `### Changed`, `### Fixed`,
`### Removed`, `### Documentation` or `### Developer & Internal Changes` heading.
These entries become the release notes.


## Releasing a version

1. Pick the version, following [Semantic Versioning](https://semver.org/):
    * patch (`7.2.1`): fixes only,
    * minor (`7.3.0`): new inputs or features, or changes that existing workflows keep working with,
    * major (`8.0.0`): changes that need users to edit their workflows. Also update the
      `@v7` examples in `README.md` and `docs/source/` to `@v8`,
    * pre-release (`8.0.0rc1`): published as a GitHub pre-release, and the major tag isn't moved.

2. On a new branch from `develop`, run:

    ```bash
    make prepare-release VERSION=7.3.0
    ```

    This sets the version in `src/version.py`, turns the `## Unreleased` entries into
    the `v7.3.0` section of `CHANGELOG.md`, and points the "Pinning to a Commit SHA"
    example in `docs/source/overview.md` at `v7.3.0`.

3. Add CHANGELOG entries for the Dependabot PRs merged since the last release, since
   they skip the CHANGELOG Check. This lists them:

    ```bash
    git log --oneline --first-parent v7.2.0..origin/develop --grep='/dependabot/'
    ```

4. Run `make`, then open a PR into `develop`.

5. Merge it. The Release workflow then, on the merge commit:
    * runs the tests,
    * creates the annotated tag `v7.3.0`,
    * publishes the GitHub release `v7.3.0`, marked Latest, with that version's CHANGELOG
      section and the list of commits since the previous release,
    * moves `v7` to it, so workflows using `@v7` get the new release.

6. To show the new version on GitHub Marketplace, open the release on the
   [Releases page](https://github.com/VatsalJagani/splunk-app-action/releases), click
   Edit, tick "Publish this Action to the GitHub Marketplace" and click Update release.
   GitHub only offers this in the release form, so the workflow can't do it. It only
   changes which version the Marketplace page shows: `@v7` users get the new release in
   step 5 either way.


## If a release fails

Nothing is pushed until the tests pass and the release notes are written, so a failure
there leaves nothing to clean up: fix it in a PR, and the release runs again when that PR
merges. Each step of the workflow runs only if it isn't done yet, so if it fails later
(e.g. after pushing the tag), re-run it from the Actions tab (Release, then Run workflow
on `develop`) to finish the remaining steps.

The workflow also stops with an error if `src/version.py` names a version older than the
newest release (e.g. after a bad merge), instead of publishing it as Latest and moving the
major tag back.


## Docs

The docs at [splunk-app-action.readthedocs.io](https://splunk-app-action.readthedocs.io/)
are built by Read the Docs from this repo (see `.readthedocs.yaml`). Which branches and
tags it builds is set in the Read the Docs project, not in this repo.


## Note from actions/upload-artifact - Zipped Artifact Downloads

During a workflow run, files are uploaded and downloaded individually using the upload-artifact and download-artifact actions. However, when a workflow run finishes and an artifact is downloaded from either the UI or through the download api, a zip is dynamically created with all the file contents that were uploaded. There is currently no way to download artifacts after a workflow run finishes in a format other than a zip or to download artifact contents individually. One of the consequences of this limitation is that if a zip is uploaded during a workflow run and then downloaded from the UI, there will be a double zip created.
