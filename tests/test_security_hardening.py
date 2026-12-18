import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_production_requires_jwt_secret():
    env = os.environ.copy()
    env["APP_ENV"] = "production"
    env.pop("JWT_SECRET", None)
    result = subprocess.run(
        [sys.executable, "-c", "import app.security"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "JWT_SECRET is required in production" in result.stderr


def test_rejects_short_configured_jwt_secret():
    env = os.environ.copy()
    env["APP_ENV"] = "production"
    env["JWT_SECRET"] = "too-short"
    result = subprocess.run(
        [sys.executable, "-c", "import app.security"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "at least 32 bytes" in result.stderr


def test_password_policy_requires_12_to_128_characters(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    from app.security import UserCreate

    with pytest.raises(ValidationError):
        UserCreate(email="clinician@example.org", password="short")
    with pytest.raises(ValidationError):
        UserCreate(email="clinician@example.org", password="x" * 129)
    valid = UserCreate(email="clinician@example.org", password="correct-horse-42")
    assert valid.password == "correct-horse-42"
