"""Static checks on action.yml and the GitHub workflows.

These catch mistakes that unit tests of src/ never see and that otherwise only
show up after a merge, when the action or a workflow runs for real:

* a workflow or action.yml that no longer parses,
* a third-party action referenced by a movable tag instead of a pinned SHA,
* the integration tests drifting back to testing the published ``@develop``
  action instead of the code in the PR,
* a new integration test job that is not part of the pass/fail summary,
* an input declared in action.yml that never reaches the Python code (or the
  other way round).
"""

# pyright: reportAny=false
# pyright: reportExplicitAny=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
ACTION_FILE = REPO_ROOT / "action.yml"

WORKFLOW_FILES = sorted(WORKFLOWS_DIR.glob("*.yml"))
INTEGRATION_WORKFLOWS = ["test-integration.yml", "reusable-integration-test.yml"]

SHA_PINNED = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")


def _load(path: Path) -> dict[Any, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path.name} did not parse to a mapping"
    return data


def _on(workflow: dict[Any, Any]) -> dict[str, Any]:
    # PyYAML reads the bare key `on` as the boolean True.
    triggers = workflow.get("on", workflow.get(True))
    assert isinstance(triggers, dict)
    return triggers


def _all_uses(node: Any) -> list[str]:
    """Every value of a ``uses:`` key anywhere in the parsed YAML."""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "uses" and isinstance(value, str):
                found.append(value.strip())
            else:
                found.extend(_all_uses(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_all_uses(item))
    return found


def test_workflow_files_found():
    assert WORKFLOW_FILES, "no workflow files found"
    assert ACTION_FILE.exists()


@pytest.mark.parametrize("path", [*WORKFLOW_FILES, ACTION_FILE], ids=lambda p: p.name)
def test_yaml_parses(path: Path):
    _load(path)


@pytest.mark.parametrize("path", [*WORKFLOW_FILES, ACTION_FILE], ids=lambda p: p.name)
def test_third_party_actions_are_pinned_to_a_commit_sha(path: Path):
    unpinned = [
        uses
        for uses in _all_uses(_load(path))
        if not uses.startswith(("./", "docker://")) and not SHA_PINNED.match(uses)
    ]
    assert not unpinned, f"{path.name}: pin these to a full commit SHA: {unpinned}"


@pytest.mark.parametrize("name", INTEGRATION_WORKFLOWS)
def test_integration_tests_run_the_local_action(name: str):
    uses = _all_uses(_load(WORKFLOWS_DIR / name))
    published = [u for u in uses if u.lower().startswith("vatsaljagani/splunk-app-action@")]
    assert not published, (
        f"{name} runs the published action ({published}); use `./` so a PR tests its own code"
    )
    assert "./" in uses, f"{name} never runs the action under test"


def test_integration_tests_run_on_pull_requests_to_develop():
    triggers = _on(_load(WORKFLOWS_DIR / "test-integration.yml"))
    assert "develop" in triggers["pull_request"]["branches"]


def test_unit_tests_run_on_pull_requests_to_develop():
    triggers = _on(_load(WORKFLOWS_DIR / "test.yml"))
    assert "develop" in triggers["pull_request"]["branches"]


def test_every_integration_job_is_in_the_summary():
    jobs = _load(WORKFLOWS_DIR / "test-integration.yml")["jobs"]
    summary = jobs["test-summary"]
    needs = set(summary["needs"])
    script = "\n".join(step.get("run", "") for step in summary["steps"])

    test_jobs = {name for name in jobs if name != "test-summary"}
    assert test_jobs - needs == set(), f"jobs missing from test-summary needs: {test_jobs - needs}"
    not_checked = {name for name in test_jobs if f"needs.{name}.result" not in script}
    assert not not_checked, f"test-summary never checks the result of: {not_checked}"


def test_action_inputs_reach_the_python_code():
    action = _load(ACTION_FILE)
    declared = set(action["inputs"])

    run_step = next(
        step for step in action["runs"]["steps"] if step.get("id") == "run_splunk_app_action"
    )
    passed = {
        key.removeprefix("INPUT_").lower() for key in run_step["env"] if key.startswith("INPUT_")
    }
    # my_github_token reaches the code as GITHUB_TOKEN, not INPUT_MY_GITHUB_TOKEN.
    passed.add("my_github_token")
    # Set by the action itself from the branch name, not by the user.
    passed.discard("current_branch_name")

    assert declared - passed == set(), (
        f"inputs declared but never passed to src/main.py: {declared - passed}"
    )
    assert passed - declared == set(), (
        f"INPUT_ env vars with no matching input: {passed - declared}"
    )
