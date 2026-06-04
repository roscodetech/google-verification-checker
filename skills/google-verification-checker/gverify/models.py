"""Immutable result/enums shared across the engine."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    MANUAL = "MANUAL"
    NA = "N/A"


class Requirement(str, Enum):
    HOMEPAGE = "App Homepage"
    PRIVACY_POLICY = "Privacy Policy"
    BRANDING = "App Identity & Branding"
    DOMAIN_VERIFICATION = "Domain Verification"
    DEMO_VIDEO = "Demo Video"
    MINIMUM_SCOPES = "Requesting Minimum Scopes"
    USE_CASES = "Application Use Cases"
    IN_APP_TESTING = "In-app Testing"
    CLOUD_ABUSE = "Cloud Abuse Project History"
    CASA = "CASA Security Assessment"
    DATA_PORTABILITY = "Data Portability Apps"
    AIML_DISCLOSURE = "AI/ML Training Disclosure"
    SUPPORT_PAGES = "Supporting Pages"


@dataclass(frozen=True)
class CheckResult:
    requirement: Requirement
    verdict: Verdict
    message: str
    evidence: dict = field(default_factory=dict)
    needs_judgment: bool = False

    def to_dict(self) -> dict:
        return {
            "requirement": self.requirement.value,
            "verdict": self.verdict.value,
            "message": self.message,
            "evidence": self.evidence,
            "needs_judgment": self.needs_judgment,
        }
