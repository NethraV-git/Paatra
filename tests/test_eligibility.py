"""Sample student profiles (test data only, not real students) and the expected matches.

Run:  python -m pytest
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
from eligibility import evaluate_all  # noqa: E402


@pytest.fixture(scope="module")
def schemes(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("data") / "test.db")
    db.init_db(path)
    con = db.connect(path)
    yield db.load_schemes(con)
    con.close()


BASE = {"citizen": "y", "state": "Karnataka", "gender": "m", "category": "GEN", "religion": "none",
        "disability": "0", "esm": "n", "other_scholarship": "n", "results_pending": "n"}


def statuses(schemes, **profile):
    return {r["scheme"]["id"]: r["status"] for r in evaluate_all(schemes, {**BASE, **profile})}


def test_engineering_girl_low_income(schemes):
    s = statuses(schemes, gender="f", level="ug1", institution="aicte", regular="y", top80="y",
                 marks="88", income="300000", only_child="n")
    assert s["pragati"] == "eligible"
    assert s["csss"] == "eligible"
    assert s["cbse_sgc"] == "not_eligible"


def test_nmmss_sc_relaxation(schemes):
    s = statuses(schemes, category="SC", level="c8", school="gov", marks="52", income="200000")
    assert s["nmmss"] == "eligible"            # 50% cut-off for SC
    s = statuses(schemes, category="GEN", level="c8", school="gov", marks="52", income="200000")
    assert s["nmmss"] == "not_eligible"        # 55% for General


def test_single_girl_child_cbse(schemes):
    s = statuses(schemes, gender="f", level="c11", board="cbse", class10="74", marks="74",
                 income="900000", only_child="y")
    assert s["cbse_sgc"] == "eligible"


def test_unsure_percentile_needs_confirmation(schemes):
    s = statuses(schemes, level="ug2", institution="other", regular="y", top80="u", marks="80", income="400000")
    assert s["csss"] == "check"


def test_pending_results_turn_marks_into_confirm(schemes):
    s = statuses(schemes, religion="muslim", level="c11", board="other", class10="", marks="",
                 results_pending="y", income="150000")
    assert s["pms_minority"] == "check"


def test_non_citizen_fails_everything(schemes):
    s = statuses(schemes, citizen="n", level="ug1", income="100000")
    assert set(s.values()) == {"not_eligible"}


def test_reasons_are_given(schemes):
    res = evaluate_all(schemes, {**BASE, "level": "pg", "regular": "y", "top80": "y", "income": "600000"})
    csss = next(r for r in res if r["scheme"]["id"] == "csss")
    assert "₹4.5 lakh" in csss["reasons"][0]
