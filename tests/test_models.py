from gverify.models import CheckResult, Requirement, Verdict


def test_verdict_values():
    assert Verdict.NA.value == "N/A"
    assert Verdict.PASS.value == "PASS"


def test_checkresult_is_immutable_and_serializes():
    r = CheckResult(
        requirement=Requirement.HOMEPAGE,
        verdict=Verdict.PASS,
        message="Homepage is live over HTTPS.",
        evidence={"status": 200},
    )
    assert r.needs_judgment is False
    d = r.to_dict()
    assert d == {
        "requirement": "App Homepage",
        "verdict": "PASS",
        "message": "Homepage is live over HTTPS.",
        "evidence": {"status": 200},
        "needs_judgment": False,
    }
    import dataclasses
    try:
        r.verdict = Verdict.FAIL  # type: ignore[misc]
        assert False, "should be frozen"
    except dataclasses.FrozenInstanceError:
        pass
