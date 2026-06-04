import json
from pathlib import Path

from gverify.scopes import (
    applicable_requirements,
    classify,
    load_registry,
)

REG = load_registry()


def test_registry_loads_and_has_known_scopes():
    assert "https://www.googleapis.com/auth/calendar" in REG
    assert REG["openid"]["sensitivity"] == "non-sensitive"


def test_classify_known_sensitive_scope():
    info = classify("https://www.googleapis.com/auth/calendar", REG)
    assert info.sensitivity == "sensitive"
    assert info.requires_demo_video is True
    assert info.requires_casa is False


def test_classify_unknown_scope_flags_unknown():
    info = classify("https://example.com/auth/made-up", REG)
    assert info.sensitivity == "unknown"


def test_applicable_requirements_for_restricted():
    reqs = applicable_requirements(
        ["https://mail.google.com/", "openid"], REG
    )
    assert reqs["casa"] is True
    assert reqs["demo_video"] is True
    assert reqs["privacy_policy"] is True


def test_applicable_requirements_nonsensitive_only():
    reqs = applicable_requirements(["openid", "email", "profile"], REG)
    assert reqs["casa"] is False
    assert reqs["demo_video"] is False
