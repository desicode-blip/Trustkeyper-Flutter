"""Synthetic TEST onboarding and verified, server-owned beneficiary references."""

from backend.domain.payments.finance.base import path
from backend.domain.payments.finance.model import digest, record, reference, require


class Beneficiaries:
    async def bind_sandbox(self, auth, data):
        """Explicit legacy sandbox fixture, never evidence of a real bank check."""
        uid, _ = await self.identity(auth, operator=True)
        data = record(data)
        require(data.get("acknowledgeTestFixtureOnly") is True, "Acknowledge that this is a sandbox fixture, not Live bank verification.")
        evidence = reference(data.get("testEvidence"))
        expiry = data.get("evidenceExpiresAtMs", self.now() + 86400000)
        require(type(expiry) is int and self.now() < expiry <= self.now() + 86400000,
                "Test evidence must expire within 24 hours.")
        agreement = await self.read("Contracts", reference(data.get("contractId")))
        recipient, role = reference(data.get("recipientUid")), data.get("role")
        require(agreement.get("mode") == "test" and role in ("owner", "broker"), "Choose a Test contract and role.")
        require((recipient == agreement["brokerUid"] if role == "broker" else recipient in [row["uid"] for row in agreement["owners"]]), "Recipient role does not match.")
        account_id = reference(data.get("accountId"))
        account = await self.provider.account(account_id)
        require(account.get("id") == account_id and account.get("type") == "route" and account.get("status") == "created", "The sandbox account does not match this merchant.")
        id = digest([recipient, role])
        async def save(tx):
            old = record(await tx.get(path("Beneficiaries", id)))
            claim = record(await tx.get(path("BeneficiaryClaims", account_id)))
            require(not old or old.get("accountId") == account_id, "Bank changes require a separate reviewed operation.")
            require(not claim or claim.get("recipientUid") == recipient, "This provider account is bound to another app identity.")
            tx.set(path("Beneficiaries", id), {"id": id, "mode": "test", "synthetic": True,
                "recipientUid": recipient, "role": role, "accountId": account_id, "kind": "legacy_test_fixture",
                "testEvidence": evidence, "evidenceExpiresAtMs": expiry,
                "ready": True, "state": "test_fixture", "bankVerification": "not_live_verified",
                "createdBy": uid, "createdAtMs": old.get("createdAtMs", self.now()), "updatedAtMs": self.now()})
            tx.set(path("BeneficiaryClaims", account_id), {"mode": "test", "recipientUid": recipient})
        await self.store.transaction(save)
        await self.audit(id, "legacy_sandbox_binding", {"operatorUid": uid, "evidence": evidence})
        return {"id": id, "mode": "test", "ready": True, "bankVerification": "not_live_verified"}

    async def onboard(self, auth, data):
        uid, _ = await self.identity(auth, operator=True)
        data = record(data)
        agreement = await self.read("Contracts", reference(data.get("contractId")))
        recipient = reference(data.get("recipientUid"))
        role = data.get("role")
        require(agreement and agreement.get("mode") == "test" and role in ("owner", "broker"), "Choose a Test contract/role.")
        valid = recipient == agreement["brokerUid"] if role == "broker" else recipient in [row["uid"] for row in agreement["owners"]]
        require(valid, "Recipient does not have this contract role.")
        id = digest([recipient, role])
        reference(data.get("requestId"))
        operation = digest(["synthetic_bank_v1", recipient, role])
        async def reserve(tx):
            old = record(await tx.get(path("Beneficiaries", id)))
            if old:
                require(old.get("operationId") == operation or old.get("ready"), "Resume the existing beneficiary operation.")
                return old
            value = {"id": id, "mode": "test", "synthetic": True, "recipientUid": recipient, "role": role,
                     "operationId": operation, "state": "creating", "ready": False, "createdBy": uid,
                     "createdAtMs": self.now(), "updatedAtMs": self.now()}
            tx.set(path("Beneficiaries", id), value)
            return value
        value = await self.store.transaction(reserve)
        if not value.get("accountId"):
            # Composite onboarding has its own documented Idempotency-Key contract.
            account = await self.provider.create_test_account(value["operationId"], role)
            require(account.get("type") == "route", "Provider did not create a Route destination.")
            account_id = reference(account.get("id"))
            product_id = reference(record(account.get("product_config")).get("id"))
            async def assign(tx):
                current = record(await tx.get(path("Beneficiaries", id)))
                claim = record(await tx.get(path("BeneficiaryClaims", account_id)))
                require(not claim or claim.get("recipientUid") == recipient, "Provider account belongs to another app identity.")
                require(not current.get("accountId") or current["accountId"] == account_id, "Beneficiary identity changed.")
                tx.update(path("Beneficiaries", id), {"accountId": account_id, "productId": product_id,
                    "state": "checking", "updatedAtMs": self.now()})
                tx.set(path("BeneficiaryClaims", account_id), {"mode": "test", "recipientUid": recipient})
            await self.store.transaction(assign)
        value = await self.verify_beneficiary(id)
        await self.audit(id, "test_beneficiary", {"operatorUid": uid, "ready": value["ready"]})
        return {key: value.get(key) for key in ("id", "mode", "synthetic", "role", "recipientUid", "ready", "state", "accountId", "productId")}

    async def verify_beneficiary(self, id):
        value = await self.read("Beneficiaries", id)
        require(value.get("mode") == "test" and value.get("synthetic") is True, "Only synthetic Test bank destinations are enabled.")
        account = await self.provider.account(value["accountId"])
        if value.get("kind") == "legacy_test_fixture":
            require(account.get("id") == value["accountId"] and account.get("type") == "route" and
                    account.get("status") == "created" and value.get("evidenceExpiresAtMs", 0) > self.now(),
                    "Refresh the operator's Test-only sandbox fixture evidence.")
            return value
        product = await self.provider.product(value["accountId"], value["productId"])
        require(account.get("id") == value["accountId"] and account.get("type") == "route" and
                product.get("id") == value["productId"] and product.get("account_id", value["accountId"]) == value["accountId"]
                and product.get("product_name") == "route", "Account/product identity mismatch.")
        destinations = record(product.get("active_configuration")).get("settlement_accounts", [])
        bank_verified = any(row.get("method") == "bank_account" and row.get("verification_status") == "verified"
                            and row.get("active") is True for row in destinations if isinstance(row, dict))
        ready = account.get("status") == "created" and product.get("activation_status") == "activated" and bank_verified
        await self.change("Beneficiaries", id, {"ready": ready, "state": "ready" if ready else "provider_review"})
        return await self.read("Beneficiaries", id)
