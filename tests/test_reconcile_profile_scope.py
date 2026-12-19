"""Profile compatibility for reconciliation across statement periods."""

import re

import pytest
from pydantic import ValidationError

from papertrail.commands.reconcile import _insurance_period_start
from papertrail.config import ReconciliationSettings


@pytest.mark.parametrize(
    ("interval", "expected"),
    [
        ("2026-12-29 to 2027-01-03", "2026-12-29"),
        ("03/01/2027 to 03/01/2027", "2027-01-03"),
        ("29/02/2026 to 03/03/2026", None),
        ("2026-01-10 to 2026-01-09", None),
        ("2026-01-10 to 2026-02-30", None),
        ("2026-01-10 to ", None),
    ],
)
def test_coverage_interval(interval, expected):
    period = re.fullmatch(r"(?P<start>[0-9/-]+) to (?P<end>[0-9/-]*)", interval)
    assert _insurance_period_start(period) == expected


def test_legacy_coverage_date():
    period = re.fullmatch(r"([0-9]+)/([0-9]+)/([0-9]+)", "29/02/2024")
    assert _insurance_period_start(period) == "2024-02-29"


def test_statements_reserve_only_their_own_postings():
    policy = ReconciliationSettings(
        card_statements={
            "aaaaaaaa": {"postings": {"12345678": {"description": "First"}}},
            "bbbbbbbb": {"postings": {"87654321": {"description": "Second"}}},
        }
    )
    assert policy.other_statement_proofs("aaaaaaaa") == {"87654321"}
    assert policy.other_statement_proofs("bbbbbbbb") == {"12345678"}
    assert policy.other_statement_proofs("cccccccc") == {"12345678", "87654321"}
    assert ReconciliationSettings().other_statement_proofs("aaaaaaaa") == set()


def test_ambiguous_reservation_cannot_authorize_either_statement():
    policy = ReconciliationSettings(
        card_statements={
            "aaaaaaaa": {"postings": {"12345678": {}}},
            "bbbbbbbb": {"postings": {"12345678": {}}},
        }
    )
    for statement in policy.card_statements:
        assert "12345678" in policy.other_statement_proofs(statement)


@pytest.mark.parametrize("statement,proof", [("bad", "aaaaaaaa"), ("aaaaaaaa", "bad")])
def test_invalid_reservation_keys(statement, proof):
    with pytest.raises(ValidationError):
        ReconciliationSettings(card_statements={statement: {"postings": {proof: {}}}})
