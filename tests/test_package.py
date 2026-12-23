import re
from importlib.metadata import requires, version

import ailurus as pd


def test_version_matches_metadata():
    assert pd.__version__ == version("pyailurus")


def test_depends_on_pynumerus_not_numpy():
    names = {re.match(r"[\w.-]+", r)[0].lower() for r in requires("pyailurus")}
    assert "pynumerus" in names
    assert "numpy" not in names
