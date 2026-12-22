"""Check the smoke-test entry point without importing the app or opening a database."""
import builtins
import os
from pathlib import Path
import runpy

import pytest


@pytest.mark.parametrize("test_url", [None, "", "   ", "postgresql://runtime.invalid/school"])
def test_smoke_tests_refuse_runtime_database(monkeypatch, test_url):
    runtime_url = "postgresql://runtime.invalid/school"
    monkeypatch.setenv("DATABASE_URL", runtime_url)
    if test_url is None:
        monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("TEST_DATABASE_URL", test_url)

    original_import = builtins.__import__

    def prevent_app_import(name, *args, **kwargs):
        assert name.split(".", 1)[0] != "app", "guard must run before importing the app"
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", prevent_app_import)
    entrypoint = Path(__file__).with_name("test_main.py")
    expected = pytest.UsageError if test_url == runtime_url else pytest.skip.Exception
    with pytest.raises(expected, match="TEST_DATABASE_URL"):
        runpy.run_path(str(entrypoint))
    assert os.environ["DATABASE_URL"] == runtime_url
