# Release Process

A release is one PR, opened by a workflow. Once it's merged into `develop`, you run the
[Release workflow](../.github/workflows/release.yml), which does the rest. Neither
workflow runs on its own, so ordinary merges never release anything.

| Step | Who |
| --- | --- |
| Add a CHANGELOG entry in each PR | The PR's author (the CHANGELOG Check enforces it, except for Dependabot) |
| Choose the version and start the release | You: run the Prepare release workflow |
| Check the notes and add the Dependabot updates in the release PR | You, or whoever you ask, then you merge it |
| Start the Release workflow | You: run it on `develop` after merging the release PR |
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

2. In the Actions tab, open Prepare release, click Run workflow on `develop`, and enter
   the version without the `v` (e.g. `7.3.0`). It opens the PR "Release v7.3.0", which
   sets the version in `src/version.py`, turns the `## Unreleased` entries into the
   `v7.3.0` section of `CHANGELOG.md`, and points the "Pinning to a Commit SHA" example
   in `docs/source/overview.md` at `v7.3.0`. Its description lists the Dependabot PRs
   merged since the last release.

3. In that PR, check the notes, and add entries for the Dependabot updates worth
   mentioning, since Dependabot PRs skip the CHANGELOG Check.

4. Merge it.

5. In the Actions tab, open Release and click Run workflow on `develop`. On `develop`'s
   newest commit it:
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

You can also prepare a release by hand: run `make prepare-release VERSION=7.3.0` on a
new branch from `develop`, then `make`, and open the PR yourself.


## Things to know

* The Prepare release workflow needs the repository setting "Allow GitHub Actions to
  create and approve pull requests" (Settings, Actions, General, Workflow permissions).
* GitHub doesn't run the PR checks on a PR opened by a workflow, so the Prepare release
  workflow starts the unit and integration test workflows on the release branch itself.
  Their results show on the PR. The Release workflow runs the tests again before tagging.
* If something merges into `develop` while the release PR is open, run Prepare release
  again with the same version. It rebuilds the release PR from the new `develop`, so add
  any changes you made in the PR again.
* When the version in `src/version.py` is already released, the Release workflow says so
  and does nothing.


## If a release fails

Nothing is pushed until the tests pass and the release notes are written, so a failure
there leaves nothing to clean up: fix it in a PR, merge it and run Release again. Each
step of the workflow runs only if it isn't done yet, so if it fails later (e.g. after
pushing the tag), run it again to finish the remaining steps.

The workflow also stops with an error if `src/version.py` names a version older than the
newest release (e.g. after a bad merge), instead of publishing it as Latest and moving the
major tag back.


## Docs

The docs at [splunk-app-action.readthedocs.io](https://splunk-app-action.readthedocs.io/)
are built by Read the Docs from this repo (see `.readthedocs.yaml`). Which branches and
tags it builds is set in the Read the Docs project, not in this repo.


## Note from actions/upload-artifact - Zipped Artifact Downloads

During a workflow run, files are uploaded and downloaded individually using the upload-artifact and download-artifact actions. However, when a workflow run finishes and an artifact is downloaded from either the UI or through the download api, a zip is dynamically created with all the file contents that were uploaded. There is currently no way to download artifacts after a workflow run finishes in a format other than a zip or to download artifact contents individually. One of the consequences of this limitation is that if a zip is uploaded during a workflow run and then downloaded from the UI, there will be a double zip created.
