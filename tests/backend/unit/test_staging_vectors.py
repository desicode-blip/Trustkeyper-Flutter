"""Frozen expected results independently evaluated by staging's JS services."""

import json
from pathlib import Path

import pytest

from backend.domain.agreements.agreement_review import reviewSnapshot
from backend.domain.agreements.agreement_approvals import approvalDigest
from backend.domain.payments.rent_payments import rentPeriods
from backend.domain.tenancy.move_out_workflow import splitMoveOutCost
from backend.domain.tk2.tk2 import tk2CheckCode
from backend.domain.accounts.email_otp import normalizeEmail
from backend.shared.compat import _clean_json

VECTORS = json.loads(
    (Path(__file__).parent / "fixtures/staging-contracts.json").read_text(
        encoding="utf-8"
    )
)["cases"]


def review(value):
    snapshot = reviewSnapshot(value)
    return {"snapshot": snapshot, "digest": approvalDigest(snapshot)}


OPERATIONS = {
    "review": review,
    "rent": rentPeriods,
    "split": splitMoveOutCost,
    "visit": tk2CheckCode,
    "email": normalizeEmail,
}


@pytest.mark.parametrize(
    "vector", VECTORS, ids=[f"{v['operation']}-{i}" for i, v in enumerate(VECTORS)]
)
def test_independent_staging_contract(vector):
    function = OPERATIONS[vector["operation"]]
    if "errorCode" in vector:
        with pytest.raises(Exception) as error:
            function(*vector["args"])
        assert getattr(error.value, "code", "internal") == vector["errorCode"]
    else:
        assert _clean_json(function(*vector["args"])) == vector["expected"]
