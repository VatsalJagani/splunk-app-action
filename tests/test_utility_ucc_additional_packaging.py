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
from typing import Any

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
