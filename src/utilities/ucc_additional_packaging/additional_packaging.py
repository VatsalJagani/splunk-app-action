# This file is generated and maintained by splunk-app-action (https://github.com/VatsalJagani/splunk-app-action)
# To modify anything create Pull Request on the splunk-app-action GitHub repository.
# Version - 2026-12-10

import configparser
import os
import re

# splunk-sdk major versions the generated input wrapper is tested with
# (splunk-sdk 2.0.2, 2.1.1 and 3.0.2 in splunk-app-action's tests).
TESTED_SPLUNK_SDK_MAJOR_VERSIONS = (2, 3)


def print_warning(message: str) -> None:
    """
    Print a build warning. On GitHub Actions it also shows as a warning annotation on the run.
    """
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=additional_packaging.py::{message}")
    else:
        print(f"WARNING: {message}")


def get_all_stanzas(config_file_path: str) -> list[str]:
    """
    Retrieves all stanzas (sections) from a configuration file.

    Args:
        config_file_path (str): Path to the configuration file.

    Returns:
        list: A list of stanza (section) names.

    Raises:
        configparser.Error: If there's an error parsing the configuration file.
    """
    try:
        config = configparser.ConfigParser()
        config.read(config_file_path)

        return config.sections()

    except configparser.Error as e:
        raise ValueError(f"Error parsing configuration file '{config_file_path}': {e}") from e


def get_all_input_names(addon_name: str) -> list[str]:
    """
    Get all Input names from Add-on
    """
    return get_all_stanzas(os.path.join("output", addon_name, "default", "inputs.conf"))


def generate_input_handler_file(addon_name: str, input_name: str) -> None:
    _file_path = os.path.join("output", addon_name, "bin", f"{input_name}_handler.py")

    if os.path.exists(_file_path):
        print(f"Input handler python file for {input_name} already created by user ignoring.")
        return
    else:
        print(f"Creating input handler python file for {input_name}.")

    _content = """
from splunklib import modularinput as smi


def validate_input(session_key: str, input_script: smi.Script, definition: smi.ValidationDefinition):
    return


def stream_events(session_key: str, input_script: smi.Script, inputs: smi.InputDefinition, event_writer: smi.EventWriter):
    return

"""

    with open(_file_path, "w") as f:
        f.write(_content)


def modify_original_input_py_file(addon_name: str, input_name: str) -> None:
    file_path = os.path.join("output", addon_name, "bin", f"{input_name}.py")
    with open(file_path) as f:
        file_content = f.read()

    # Insert import statement for your modular input
    new_content = re.sub(
        r"(?m)^(import[^\n]*)$(?!.*^import[^\n]*)",
        r"\1\nimport " + input_name + "_handler",
        file_content,
        flags=re.DOTALL,
    )
    if new_content == file_content:
        raise RuntimeError(
            f"Import injection did not match in {file_path} — UCC output format may have changed"
        )
    file_content = new_content

    # Update validate_input method
    pattern_validate_input_fun = r"def validate_input[\w\W]*?return\n"
    replacement_content_validate_input_fun = f"def validate_input(self, definition: smi.ValidationDefinition):\n        {input_name}_handler.validate_input(definition.metadata['session_key'], self, definition)\n\n"

    new_content = re.sub(
        pattern_validate_input_fun, replacement_content_validate_input_fun, file_content
    )
    if new_content == file_content:
        raise RuntimeError(
            f"validate_input pattern did not match in {file_path} — UCC output format may have changed"
        )
    file_content = new_content

    # Update stream_events method
    pattern_stream_events_fun = r"def stream_events[\w\W]*?(?:\n\n)"
    replacement_content_stream_events_fun = f"def stream_events(self, inputs: smi.InputDefinition, event_writer: smi.EventWriter):\n        {input_name}_handler.stream_events(inputs.metadata['session_key'], self, inputs, event_writer)\n\n\n"

    new_content = re.sub(
        pattern_stream_events_fun, replacement_content_stream_events_fun, file_content
    )
    if new_content == file_content:
        raise RuntimeError(
            f"stream_events pattern did not match in {file_path} — UCC output format may have changed"
        )
    file_content = new_content

    # splunk-sdk 3.x no longer sets Script._input_definition, so the wrapper must not use it.
    if "_input_definition" in file_content:
        raise RuntimeError(
            f"{file_path} still uses `_input_definition` after the rewrite, which fails on splunk-sdk 3.x — UCC output format may have changed"
        )

    with open(file_path, "w") as f:
        f.write(file_content)


def get_bundled_splunk_sdk_version(addon_name: str) -> str | None:
    """
    Get the splunk-sdk version that `ucc-gen build` installed into the add-on's lib folder.
    """
    lib_dir = os.path.join("output", addon_name, "lib")
    if not os.path.isdir(lib_dir):
        return None
    for name in os.listdir(lib_dir):
        match = re.fullmatch(r"splunk_sdk-([^-]+)\.dist-info", name)
        if match:
            return match.group(1)
    return None


def check_splunk_sdk_version(addon_name: str) -> None:
    """
    Warn when the bundled splunk-sdk major version isn't one the generated input wrapper is tested with.
    """
    version = get_bundled_splunk_sdk_version(addon_name)
    if version is None:
        print(
            "Could not find the bundled splunk-sdk version, skipping the splunk-sdk version check."
        )
        return

    major = version.split(".")[0]
    if not major.isdigit() or int(major) not in TESTED_SPLUNK_SDK_MAJOR_VERSIONS:
        tested = ", ".join(f"{v}.x" for v in TESTED_SPLUNK_SDK_MAJOR_VERSIONS)
        print_warning(
            f"The add-on bundles splunk-sdk {version}, but the input wrapper made by additional_packaging.py is only tested with splunk-sdk {tested}. Check that the add-on's inputs still run."
        )


def check_input_handler_file(addon_name: str, input_name: str) -> None:
    """
    Warn when an input handler file reads `_input_definition`, which splunk-sdk 3.x no longer sets.
    """
    file_path = os.path.join("output", addon_name, "bin", f"{input_name}_handler.py")
    if not os.path.exists(file_path):
        return
    with open(file_path) as f:
        content = f.read()
    if "_input_definition" in content:
        print_warning(
            f"{input_name}_handler.py uses `_input_definition`, which splunk-sdk 3.x no longer sets, so the input fails there with AttributeError. Use the `session_key` argument that validate_input and stream_events receive instead."
        )


def additional_packaging(addon_name: str) -> None:
    print("Running additional_packaging.py for better inputs python handler file generation.")

    # Iterate over all inputs available
    for i in get_all_input_names(addon_name):
        print(f"Processing Input={i}")
        generate_input_handler_file(addon_name, i)
        modify_original_input_py_file(addon_name, i)
        check_input_handler_file(addon_name, i)

    check_splunk_sdk_version(addon_name)
