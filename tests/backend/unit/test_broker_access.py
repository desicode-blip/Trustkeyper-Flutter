"""Synthetic acceptance of the production broker authorization policy."""
import pytest

from backend.domain.accounts.broker_access import broker_approved, broker_payable
from backend.infrastructure.repositories.records import TransactionRecords

PROFILE = {"roles": ["broker"], "approvalStatus": "approved"}
BANK = {"mode": "live", "uid": "broker", "role": "broker", "accountId": "acc_Synthetic",
        "productId": "acc_prd_Synthetic", "settlementAccountId": "sa_Synthetic",
        "approved": True, "ownershipVerified": True}


@pytest.fixture
def tx(monkeypatch):
    monkeypatch.setenv("GCLOUD_PROJECT", "trustkeyper")
    records = TransactionRecords(None, None)
    records.rows = {"tkLiveBeneficiaries/broker": BANK.copy()}

    async def read(path):
        return records.rows.get(path)
    records.get = read
    return records


@pytest.mark.parametrize("change", [{"approved": False}, {"mode": "test"}, {"uid": "other"},
                                    {"ownershipVerified": False}, {"role": "owner"},
                                    {"settlementAccountId": ""}, {"productId": "wrong"}])
async def test_bank_is_private_and_bound_to_the_same_broker(tx, change):
    assert await broker_approved(tx, "broker", PROFILE)
    tx.rows["tkLiveBeneficiaries/broker"].update(change)
    assert not await broker_approved(tx, "broker", PROFILE)
    assert await broker_approved(tx, "broker", PROFILE, actor={"uid": "tenant"})


async def test_revocation_and_pause_lock_business_actions(tx):
    assert not await broker_approved(tx, "broker", {**PROFILE, "approvalStatus": "pending"})
    assert not await broker_approved(tx, "broker", {**PROFILE, "paused": True})
    tx.rows["tk2AdminBrokers/broker"] = {"moneyPaused": True}
    assert not await broker_approved(tx, "broker", PROFILE)
    tx.rows.clear()
    assert not await broker_approved(tx, "broker", {**PROFILE, "bankName": "Example"})


@pytest.mark.parametrize("change", [{"settlementAccountId": "sa_Mixed"}, {"legacyBankId": "sa_Other"},
                                    {"pennySubmittedAt": True}, {"pennyBinding": "bad"},
                                    {"verificationSuspended": True}, {"ownershipVerified": False}])
async def test_penny_bank_requires_exclusive_server_binding(tx, change):
    bank = tx.rows["tkLiveBeneficiaries/broker"]
    del bank["settlementAccountId"]
    bank.update(legacyBankId="ba_Synthetic", pennySubmittedAt=1800000000, pennyBinding="a" * 64)
    assert await broker_approved(tx, "broker", PROFILE)
    bank.update(change)
    assert not await broker_approved(tx, "broker", PROFILE)


@pytest.mark.parametrize("status,allowed", [("pending", True), (None, True), ("approved", True), ("rejected", False)])
async def test_visits_need_the_bank_but_not_a_team_review(tx, status, allowed):
    profile = {"roles": ["broker"], "approvalStatus": status}
    assert await broker_payable(tx, "broker", profile) is allowed
    assert not await broker_payable(tx, "broker", {**profile, "paused": True})
    assert not await broker_payable(tx, "broker", {**profile, "roles": ["owner"]})
    del tx.rows["tkLiveBeneficiaries/broker"]
    assert not await broker_payable(tx, "broker", profile)
