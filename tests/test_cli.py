"""Tests for the envcheck CLI entry point."""
import json
import subprocess
import sys
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"


def _run(args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "envcheck", *args],
        capture_output=True,
        text=True,
        cwd=cwd or Path(__file__).resolve().parents[1],
    )


def test_cli_exit_code_dirty():
    r = _run([str(FIX / "sample_app")])
    assert r.returncode == 1, r.stdout + r.stderr


def test_cli_exit_code_clean():
    r = _run([str(FIX / "clean_app")])
    assert r.returncode == 0, r.stdout + r.stderr


def test_cli_exit_code_missing_path():
    r = _run([str(FIX / "no-such-dir-xyz")])
    assert r.returncode == 2


def test_cli_human_output_contains_undeclared():
    r = _run([str(FIX / "sample_app")])
    assert "UNDECLARED" in r.stdout
    assert "STRIPE_API_KEY" in r.stdout


def test_cli_json_output_is_valid_json():
    r = _run([str(FIX / "sample_app"), "--json"])
    assert r.returncode == 1
    data = json.loads(r.stdout)
    assert "STRIPE_API_KEY" in data["undeclared"]
    assert "REDIS_URL" in data["undeclared"]
    assert "DATABASE_URL" in data["ok"]


def test_cli_quiet_suppresses_output():
    r = _run([str(FIX / "sample_app"), "--quiet"])
    assert r.returncode == 1
    assert r.stdout == ""
