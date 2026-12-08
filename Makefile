# Makefile for easy development workflows.
# See devtools/development.md for docs.
# Note GitHub Actions call uv directly, not this Makefile.

.DEFAULT_GOAL := default

.PHONY: default install lint test upgrade clean

default: install lint test docs-check

install:
	uv sync --all-extras

lint:
	uv run python devtools/lint.py

test:
	uv run pytest

upgrade:
	uv sync --upgrade --all-extras --dev

clean:
	-rm -rf dist/
	-rm -rf *.egg-info/
	-rm -rf .pytest_cache/
	-rm -rf .mypy_cache/
	-rm -rf .ruff_cache/
	-rm -rf .venv/
	-rm -rf docs/build/
	-rm -rf src/splunk_app_action.egg-info
	-rm -rf src/utilities/logger/props.conf_temp
	-rm -rf temp_for_test
	-find . -type d -name "__pycache__" -exec rm -rf {} +


.PHONY : docs-live
docs-live :
	rm -rf docs/build/
	uv run sphinx-autobuild -b html --watch src/ docs/source/ docs/build/

.PHONY : docs-check
docs-check:
	rm -rf docs/build/
	uv sync --all-extras
	$(MAKE) -C docs html


# Prepares a release on the current branch, e.g. `make prepare-release VERSION=7.3.0`.
# Normally the Prepare release workflow does this. See devtools/release.md.
.PHONY : prepare-release
prepare-release:
	python3 devtools/prepare_release.py $(VERSION)
