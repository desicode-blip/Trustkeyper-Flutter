"""Automatic approval after onboarding: who gets it, and who never does."""

import asyncio
import copy

import pytest

from backend.domain.accounts.onboarding_approval import PAPERS, ApprovalError, OnboardingApproval

UID = "agent_1"
BANK = {"type": "bank", "accountNumber": "302145897766", "ifsc": "SBIN0020154", "consentAt": 1}


class Store:
    def __init__(self, data):
        self.data = data

    def timestamp(self):
        return "now"

    async def read(self, path):
        return copy.deepcopy(self.data.get(path))

    async def transaction(self, handler):
        draft = copy.deepcopy(self.data)

        class Tx:
            async def get(self, path):
                return copy.deepcopy(draft.get(path))

            def set(self, path, value):
                draft[path] = value

            def update(self, path, value):
                draft[path] = {**draft[path], **value}
        result = await handler(Tx())
        self.data = draft
        return result


def world(profile=None, methods=(BANK,), **extra):
    return Store({
        "users/" + UID: {"roles": ["broker"], "approvalStatus": "pending", "paused": False, **(profile or {})},
        "tk2Brokers/" + UID: {"account": {"payout": {"methods": list(methods)}}}, **extra})


def approve(store, papers=PAPERS, auth=None):
    saved = {f"users/{UID}/documents/onboarding/{paper}" for paper in papers}

    async def photo_saved(path):
        return path in saved
    service = OnboardingApproval({"uid": UID} if auth is None else auth, store, photo_saved, now=lambda: 5)
    return asyncio.run(service["approve"]({}))


def test_a_finished_onboarding_is_approved_and_recorded():
    store = world()
    assert approve(store) == {"state": "approved"}
    profile = store.data["users/" + UID]
    assert profile["approvalStatus"] == "approved" and profile["approvedBy"] == "onboarding"
    audits = [row for path, row in store.data.items() if path.startswith("adminAuditLogs/")]
    assert [(row["action"], row["brokerUid"]) for row in audits] == [("broker.approvedAfterOnboarding", UID)]


def test_asking_again_changes_nothing():
    store = world()
    approve(store)
    before = copy.deepcopy(store.data)
    assert approve(store, papers=()) == {"state": "approved"}
    assert store.data == before


@pytest.mark.parametrize("profile", [
    {"approvalStatus": "rejected"}, {"paused": True}, {"accountClosure": {"status": "closing"}},
    {"roles": ["tenant"]}, {"roles": None}, {"approvalStatus": "something"}])
def test_accounts_the_team_stopped_are_never_approved(profile):
    store = world(profile)
    before = copy.deepcopy(store.data)
    with pytest.raises(ApprovalError):
        approve(store)
    assert store.data == before


@pytest.mark.parametrize("missing", PAPERS)
def test_every_photo_is_needed(missing):
    store = world()
    with pytest.raises(ApprovalError, match="Aadhaar"):
        approve(store, [paper for paper in PAPERS if paper != missing])
    assert store.data["users/" + UID]["approvalStatus"] == "pending"


@pytest.mark.parametrize("methods", [
    (), ({"type": "upi", "upiId": "asha@ybl", "consentAt": 1},), ({**BANK, "consentAt": None},),
    ({**BANK, "ifsc": "WRONG"},), ({**BANK, "accountNumber": ""},), ("bad",)])
def test_a_confirmed_bank_is_needed(methods):
    store = world(methods=methods)
    with pytest.raises(ApprovalError, match="bank"):
        approve(store)
    assert store.data["users/" + UID]["approvalStatus"] == "pending"


def test_money_paused_by_the_office_stops_it():
    with pytest.raises(ApprovalError):
        approve(world(**{"tk2AdminBrokers/" + UID: {"moneyPaused": True}}))


def test_rejected_while_checking_stays_rejected():
    store = world()
    read = store.read

    async def late(path):
        row = await read(path)
        store.data["users/" + UID]["approvalStatus"] = "rejected"
        return row
    store.read = late
    with pytest.raises(ApprovalError):
        approve(store)
    assert store.data["users/" + UID]["approvalStatus"] == "rejected"


@pytest.mark.parametrize("auth", [{}, {"uid": "../x"}, {"uid": ""}])
def test_a_login_is_needed(auth):
    with pytest.raises(ApprovalError):
        approve(world(), auth=auth)
