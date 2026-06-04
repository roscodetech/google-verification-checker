"""Load Google's scope registry and classify requested scopes."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

_DATA = Path(__file__).parent / "data" / "scopes.json"

_SENSITIVE_OR_RESTRICTED = ("sensitive", "restricted")


@dataclass(frozen=True)
class ScopeInfo:
    scope: str
    sensitivity: str  # non-sensitive | sensitive | restricted | unknown
    requires_casa: bool
    requires_demo_video: bool


def load_registry(path: Path = _DATA) -> dict[str, dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def classify(scope: str, registry: dict[str, dict]) -> ScopeInfo:
    entry = registry.get(scope)
    if entry is None:
        return ScopeInfo(scope, "unknown", requires_casa=False, requires_demo_video=False)
    sensitivity = entry["sensitivity"]
    return ScopeInfo(
        scope=scope,
        sensitivity=sensitivity,
        requires_casa=entry.get("requires_casa", sensitivity == "restricted"),
        requires_demo_video=entry.get(
            "requires_demo_video", sensitivity in _SENSITIVE_OR_RESTRICTED
        ),
    )


def applicable_requirements(scopes: list[str], registry: dict[str, dict]) -> dict[str, bool]:
    infos = [classify(s, registry) for s in scopes]
    has_restricted = any(i.sensitivity == "restricted" for i in infos)
    has_sens_or_restr = any(i.sensitivity in _SENSITIVE_OR_RESTRICTED for i in infos)
    return {
        "demo_video": has_sens_or_restr,
        "casa": has_restricted,
        "privacy_policy": has_sens_or_restr,
        "data_portability": any("dataportability" in i.scope for i in infos),
        "aiml_disclosure": has_sens_or_restr,
    }
