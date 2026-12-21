"""Opt-in synthetic sandbox scenario. Never real tenancy or legal evidence."""

import calendar
from datetime import datetime, timedelta

from backend.domain.payments.finance.model import IST, digest, record, reference, require


class Scenarios:
    async def seed_scenario(self, auth, data):
        uid, _ = await self.identity(auth, operator=True)
        data = record(data)
        require(data.get("acknowledgeTestOnly") is True, "Acknowledge synthetic data and no real money.")
        config = await self.read("Config", "test")
        require(config.get("enabled") is True and config.get("mode") == "test" and
                config.get("evidenceExpiresAtMs", 0) > self.now(), "The server-approved Test destination evidence needs renewal.")
        request_id = reference(data.get("requestId"))
        today = datetime.fromtimestamp(self.now() / 1000, IST)
        first = (today - timedelta(days=3)).date().replace(day=1)
        absolute = today.year * 12 + today.month - 1 + 2
        year, month = absolute // 12, absolute % 12 + 1
        end = first.replace(year=year, month=month, day=calendar.monthrange(year, month)[1])
        owner, broker = "tk_finance_synthetic_owner", "tk_finance_synthetic_broker"
        existing = await self.read("Contracts", digest([uid, "contract", request_id]))
        value = existing or await self.create_contract(auth, {"requestId": request_id, "contract": {
            "mode": "test", "revision": 1, "title": "Synthetic payment and payout test",
            "owners": [{"uid": owner, "shareBps": 10000}], "brokerUid": broker,
            "tenants": [{"uid": uid, "rentPaise": 10000, "depositPaise": 20000, "maintenancePaise": 1000}],
            "ownerFeeBps": 500, "maintenanceDestination": "hold", "startDate": first.isoformat(), "endDate": end.isoformat(),
            "moveInAtMs": self.now() - 3 * 86400000, "signedTestEvidence": "synthetic_not_a_legal_signature",
            "routeFeeBudgetPaise": 1000, "separateFees": [
                {"kind": "brokerage", "payerUid": uid, "amountPaise": 2500},
                {"kind": "consultancy", "payerUid": uid, "amountPaise": 500}]}})
        for recipient, role in ((owner, "owner"), (broker, "broker")):
            await self.bind_sandbox(auth, {"contractId": value["id"], "recipientUid": recipient, "role": role,
                "accountId": config[role + "AccountId"], "testEvidence": config["testEvidence"],
                "evidenceExpiresAtMs": config["evidenceExpiresAtMs"], "acknowledgeTestFixtureOnly": True})
        await self.credit_test_reserve(auth, {"requestId": request_id, "amountPaise": 100000,
                                              "acknowledgeSyntheticBudget": True})
        return {"mode": "test", "contractId": value["id"], "synthetic": True,
                "bankVerification": "not_live_verified", "sampleCommissionBps": 500}
