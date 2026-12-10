# pyright: reportPrivateUsage=false
# pyright: reportUnusedVariable=false
# pyright: reportUnusedParameter=false
# pyright: reportMissingParameterType=false
# pyright: reportUnknownVariableType=false
# pyright: reportUnknownParameterType=false
# pyright: reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false
# pyright: reportFunctionMemberAccess=false
# pyright: reportUnannotatedClassAttribute=false
# pyright: reportUninitializedInstanceVariable=false

import os
import subprocess
import sys
from typing import Any

import pytest

from helpers.saved_values import SavedPaths  # pyright: ignore[reportMissingImports]
from utilities.ucc_additional_packaging import (  # pyright: ignore[reportMissingImports]
    UCCAdditionalPackagingUtility,
)

from .helper_test import get_temp_directory

UTILITIES_FOLDER_PATH = os.path.join(
    os.path.dirname(__file__), os.path.pardir, "src", "utilities", "ucc_additional_packaging"
)


def test_implement_utility_file_updated():
    with get_temp_directory() as temp_dir:
        input_file_path = os.path.join(temp_dir, "additional_packaging.py")

        with open(input_file_path, "w") as input_file:
            input_file.write("Old content")

        saved_paths = SavedPaths("test_app")
        utilities_file = UCCAdditionalPackagingUtility(
            saved_paths, input_file_path, os.path.join(temp_dir, "my_app")
        )
        result = utilities_file.implement_utility()

        expected_file_path = os.path.join(temp_dir, "additional_packaging.py")

        # Validate that the content of the file is updated
        with open(expected_file_path) as output_file:
            updated_content = output_file.read()

        assert "This file is generated and maintained by splunk-app-action" in updated_content
        assert "additional_packaging(addon_name: str)" in updated_content
        assert result == expected_file_path


def test_implement_utility_file_created_new():
    with get_temp_directory() as temp_dir:
        saved_paths = SavedPaths("test_app")

        utilities_file = UCCAdditionalPackagingUtility(
            saved_paths, "sample", os.path.join(temp_dir, "my_app")
        )
        result = utilities_file.implement_utility()

        expected_file_path = os.path.join(temp_dir, "additional_packaging.py")

        # Validate that the content of the file is updated
        with open(expected_file_path) as output_file:
            updated_content = output_file.read()

        assert "This file is generated and maintained by splunk-app-action" in updated_content
        assert "additional_packaging(addon_name: str)" in updated_content
        assert result == expected_file_path


def test_implement_utility_file_not_updated():
    with get_temp_directory() as temp_dir:
        input_file_path = os.path.join(temp_dir, "additional_packaging.py")

        with open(input_file_path, "w") as input_file:
            with open(os.path.join(UTILITIES_FOLDER_PATH, "additional_packaging.py")) as actual_f:
                input_file.write(actual_f.read())

        saved_paths = SavedPaths("test_app")
        utilities_file = UCCAdditionalPackagingUtility(
            saved_paths, input_file_path, os.path.join(temp_dir, "my_app")
        )
        result = utilities_file.implement_utility()

        assert result is None


# The input file `ucc-gen build` (UCC 6.6.1) writes before additional_packaging.py rewrites it.
UCC_GENERATED_INPUT = """import import_declare_test

import json
import sys

from splunklib import modularinput as smi


class MY_INPUT(smi.Script):
    def __init__(self):
        super(MY_INPUT, self).__init__()

    def get_scheme(self):
        scheme = smi.Scheme('my_input')
        scheme.description = 'my_input'
        scheme.use_external_validation = True
        scheme.streaming_mode_xml = True
        scheme.use_single_instance = False

        scheme.add_argument(
            smi.Argument(
                'name',
                title='Name',
                description='Name',
                required_on_create=True
            )
        )
        scheme.add_argument(
            smi.Argument(
                'interval',
                required_on_create=True,
            )
        )
        return scheme

    def validate_input(self, definition: smi.ValidationDefinition):
        return

    def stream_events(self, inputs: smi.InputDefinition, ew: smi.EventWriter):
        input_items = [{'count': len(inputs.inputs)}]
        for input_name, input_item in inputs.inputs.items():
            input_item['name'] = input_name
            input_items.append(input_item)
        event = smi.Event(
            data=json.dumps(input_items),
            sourcetype='my_input',
        )
        ew.write_event(event)


if __name__ == '__main__':
    exit_code = MY_INPUT().run(sys.argv)
    sys.exit(exit_code)
"""


def test_generated_stream_events_reads_session_key_from_inputs(monkeypatch):
    """splunk-sdk 3.x no longer sets Script._input_definition, so the wrapper must use `inputs`."""
    import sys
    import types

    from utilities.ucc_additional_packaging.additional_packaging import (  # pyright: ignore[reportMissingImports]
        modify_original_input_py_file,
    )

    with get_temp_directory() as temp_dir:
        bin_dir = os.path.join(temp_dir, "output", "my_ta", "bin")
        os.makedirs(bin_dir)
        input_path = os.path.join(bin_dir, "my_input.py")
        with open(input_path, "w") as f:
            f.write(UCC_GENERATED_INPUT)

        monkeypatch.chdir(temp_dir)
        modify_original_input_py_file("my_ta", "my_input")

        with open(input_path) as f:
            content = f.read()
        assert "_input_definition" not in content
        assert (
            "my_input_handler.stream_events(inputs.metadata['session_key'], self, inputs, event_writer)"
            in content
        )
        assert (
            "my_input_handler.validate_input(definition.metadata['session_key'], self, definition)"
            in content
        )

        # Run the rewritten wrapper the way splunk-sdk 3.x does: stream_events gets the
        # InputDefinition and the Script has no _input_definition attribute.
        calls: list[tuple[str, str]] = []

        class Script:
            def __init__(self):
                pass

        smi = types.SimpleNamespace(
            Script=Script, ValidationDefinition=object, InputDefinition=object, EventWriter=object
        )

        def stream_events(session_key: str, script: object, inputs: object, ew: object) -> None:
            calls.append(("stream", session_key))

        def validate_input(session_key: str, script: object, definition: object) -> None:
            calls.append(("validate", session_key))

        handler = types.SimpleNamespace(stream_events=stream_events, validate_input=validate_input)
        splunklib = types.SimpleNamespace(modularinput=smi)
        for name, module in {
            "import_declare_test": types.SimpleNamespace(),
            "my_input_handler": handler,
            "splunklib": splunklib,
            "splunklib.modularinput": smi,
        }.items():
            monkeypatch.setitem(sys.modules, name, module)

        namespace: dict[str, Any] = {"__name__": "my_input"}
        exec(compile(content, input_path, "exec"), namespace)
        script = namespace["MY_INPUT"]()
        definition = types.SimpleNamespace(metadata={"session_key": "abc123"})
        script.stream_events(definition, None)
        script.validate_input(definition)

        assert not hasattr(script, "_input_definition")
        assert calls == [("stream", "abc123"), ("validate", "abc123")]


def _write_rewritten_wrapper(temp_dir: str, ucc_generated_input: str = UCC_GENERATED_INPUT) -> str:
    """Write the UCC-generated input into output/my_ta/bin and run the rewrite on it."""
    from utilities.ucc_additional_packaging.additional_packaging import (  # pyright: ignore[reportMissingImports]
        modify_original_input_py_file,
    )

    bin_dir = os.path.join(temp_dir, "output", "my_ta", "bin")
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, "my_input.py"), "w") as f:
        f.write(ucc_generated_input)
    modify_original_input_py_file("my_ta", "my_input")
    return bin_dir


# splunk-sdk versions the generated input wrapper is checked against. 3.x stopped setting
# Script._input_definition, which is what broke the wrapper before.
REAL_SPLUNK_SDK_VERSIONS = ["2.0.2", "2.1.1", "3.0.2"]

STREAM_XML = (
    "<input><server_host>sh</server_host><server_uri>https://127.0.0.1:8089</server_uri>"
    "<session_key>abc123</session_key><checkpoint_dir>/tmp</checkpoint_dir><configuration>"
    '<stanza name="my_input://one"><param name="interval">60</param></stanza>'
    "</configuration></input>"
)
VALIDATE_XML = (
    "<items><server_host>sh</server_host><server_uri>https://127.0.0.1:8089</server_uri>"
    "<session_key>abc123</session_key><checkpoint_dir>/tmp</checkpoint_dir>"
    '<item name="one"><param name="interval">60</param></item></items>'
)
PROBE_HANDLER = """import sys


def validate_input(session_key, input_script, definition):
    sys.stderr.write(f"PROBE validate session_key={session_key}\\n")


def stream_events(session_key, input_script, inputs, event_writer):
    sys.stderr.write(f"PROBE stream session_key={session_key} inputs={sorted(inputs.inputs)}\\n")
"""


@pytest.fixture(scope="module")
def splunk_sdk_dirs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    """Install each splunk-sdk version into its own folder, without touching the test environment."""
    dirs: dict[str, str] = {}
    for version in REAL_SPLUNK_SDK_VERSIONS:
        target = str(tmp_path_factory.mktemp(f"splunk_sdk_{version}"))
        result = subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--quiet",
                "--no-deps",
                "--target",
                target,
                f"splunk-sdk=={version}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            message = f"Could not install splunk-sdk {version}: {result.stderr}"
            if os.environ.get("CI"):
                pytest.fail(message)
            pytest.skip(message)
        dirs[version] = target
    return dirs


@pytest.mark.parametrize("sdk_version", REAL_SPLUNK_SDK_VERSIONS)
def test_generated_wrapper_runs_with_real_splunk_sdk(
    monkeypatch: pytest.MonkeyPatch, splunk_sdk_dirs: dict[str, str], sdk_version: str
):
    """Run the rewritten wrapper the way Splunk does, with a real splunklib, for both the input run and validation."""
    with get_temp_directory() as temp_dir:
        monkeypatch.chdir(temp_dir)
        bin_dir = _write_rewritten_wrapper(temp_dir)
        with open(os.path.join(bin_dir, "my_input_handler.py"), "w") as f:
            f.write(PROBE_HANDLER)
        with open(os.path.join(bin_dir, "import_declare_test.py"), "w") as f:
            f.write("")

        env = {**os.environ, "PYTHONPATH": os.pathsep.join([bin_dir, splunk_sdk_dirs[sdk_version]])}
        script = os.path.join(bin_dir, "my_input.py")

        stream = subprocess.run(
            [sys.executable, script],
            input=STREAM_XML,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert stream.returncode == 0, stream.stderr
        assert "PROBE stream session_key=abc123 inputs=['my_input://one']" in stream.stderr

        validate = subprocess.run(
            [sys.executable, script, "--validate-arguments"],
            input=VALIDATE_XML,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert validate.returncode == 0, validate.stderr
        assert "PROBE validate session_key=abc123" in validate.stderr


def test_rewrite_fails_if_input_definition_is_left(monkeypatch: pytest.MonkeyPatch):
    from utilities.ucc_additional_packaging.additional_packaging import (  # pyright: ignore[reportMissingImports]
        modify_original_input_py_file,
    )

    ucc_input = UCC_GENERATED_INPUT.replace(
        "super(MY_INPUT, self).__init__()",
        "super(MY_INPUT, self).__init__()\n        self.key = self._input_definition",
    )
    with get_temp_directory() as temp_dir:
        monkeypatch.chdir(temp_dir)
        bin_dir = os.path.join(temp_dir, "output", "my_ta", "bin")
        os.makedirs(bin_dir)
        with open(os.path.join(bin_dir, "my_input.py"), "w") as f:
            f.write(ucc_input)

        with pytest.raises(RuntimeError, match="_input_definition"):
            modify_original_input_py_file("my_ta", "my_input")


@pytest.mark.parametrize(
    ("handler_code", "warns"),
    [
        (
            'def stream_events(session_key, input_script, inputs, event_writer):\n    key = input_script._input_definition.metadata["session_key"]\n',
            True,
        ),
        (
            "def stream_events(session_key, input_script, inputs, event_writer):\n    return\n",
            False,
        ),
    ],
)
def test_check_input_handler_file(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    handler_code: str,
    warns: bool,
):
    from utilities.ucc_additional_packaging.additional_packaging import (  # pyright: ignore[reportMissingImports]
        check_input_handler_file,
    )

    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with get_temp_directory() as temp_dir:
        monkeypatch.chdir(temp_dir)
        bin_dir = os.path.join(temp_dir, "output", "my_ta", "bin")
        os.makedirs(bin_dir)
        with open(os.path.join(bin_dir, "my_input_handler.py"), "w") as f:
            f.write(handler_code)

        check_input_handler_file("my_ta", "my_input")

    out = capsys.readouterr().out
    assert ("WARNING: my_input_handler.py uses `_input_definition`" in out) is warns


@pytest.mark.parametrize(
    ("dist_info", "expected"),
    [
        ("splunk_sdk-3.0.2.dist-info", None),
        ("splunk_sdk-2.1.1.dist-info", None),
        (
            "splunk_sdk-4.0.0.dist-info",
            "::warning title=additional_packaging.py::The add-on bundles splunk-sdk 4.0.0",
        ),
        (None, "skipping the splunk-sdk version check"),
    ],
)
def test_check_splunk_sdk_version(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    dist_info: str | None,
    expected: str | None,
):
    from utilities.ucc_additional_packaging.additional_packaging import (  # pyright: ignore[reportMissingImports]
        check_splunk_sdk_version,
    )

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with get_temp_directory() as temp_dir:
        monkeypatch.chdir(temp_dir)
        lib_dir = os.path.join(temp_dir, "output", "my_ta", "lib")
        os.makedirs(lib_dir)
        if dist_info:
            os.makedirs(os.path.join(lib_dir, dist_info))

        check_splunk_sdk_version("my_ta")

    out = capsys.readouterr().out
    if expected is None:
        assert out == ""
    else:
        assert expected in out
