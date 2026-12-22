"""What PyPI would refuse, and versions that have to agree."""
from pathlib import Path

import pytest
from trove_classifiers import classifiers

import streamlit_amcharts

tomllib = pytest.importorskip("tomllib")  # Python 3.11 and newer

ROOT = Path(__file__).parent.parent


def project(path):
    return tomllib.loads((ROOT / path).read_text(encoding="utf-8"))["project"]


def test_classifiers_exist_on_pypi():
    assert set(project("pyproject.toml")["classifiers"]) <= set(classifiers)


def test_versions_agree():
    version = project("pyproject.toml")["version"]
    assert version == project("streamlit_amcharts/pyproject.toml")["version"] == streamlit_amcharts.__version__
