"""Tests for envcheck.scanner — pure parsing / classification logic."""
from pathlib import Path

import pytest

from envcheck.scanner import scan

FIX = Path(__file__).parent / "fixtures"


def test_sample_app_detects_undeclared_python():
    result = scan(FIX / "sample_app")
    assert "STRIPE_API_KEY" in result.undeclared


def test_sample_app_detects_undeclared_js():
    result = scan(FIX / "sample_app")
    assert "REDIS_URL" in result.undeclared


def test_sample_app_detects_undeclared_yaml_template():
    result = scan(FIX / "sample_app")
    assert "FEATURE_X" in result.undeclared


def test_sample_app_detects_ok_overlap():
    """Vars that are both declared and used should land in .ok."""
    result = scan(FIX / "sample_app")
    for v in ("DATABASE_URL", "SECRET_KEY", "LOG_LEVEL", "PORT", "DEBUG"):
        assert v in result.ok, f"expected {v} in ok, got {result.ok}"


def test_sample_app_detects_unused():
    """Vars declared in .env.example but never referenced should land in .unused."""
    result = scan(FIX / "sample_app")
    assert "UNUSED_VAR" in result.unused
    assert "API_TOKEN" in result.unused


def test_clean_app_has_no_drift():
    """A fixture with matching declared+used vars should be clean."""
    result = scan(FIX / "clean_app")
    assert result.undeclared == set()
    assert result.unused == set()
    assert result.ok == {"DATABASE_URL", "APP_PORT", "LOG_LEVEL"}


def test_scan_collects_locations():
    result = scan(FIX / "sample_app")
    assert "app.py" in "\n".join(result.used_locations["DATABASE_URL"])
    assert "server.js" in "\n".join(result.used_locations["DATABASE_URL"])


def test_scan_rejects_missing_path(tmp_path):
    with pytest.raises(FileNotFoundError):
        scan(tmp_path / "does-not-exist")


def test_scan_rejects_file_not_dir(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hi")
    with pytest.raises(NotADirectoryError):
        scan(f)
