"""Synthetic TEST onboarding and verified, server-owned beneficiary references."""

from backend.domain.payments.finance.base import path
from backend.domain.payments.finance.model import RouteAccessDenied, digest, record, reference, require, verified_route_bank


class Beneficiaries:
    async def check_bank(self, auth, data):
        """Refresh a contract destination without creating or rebinding a bank."""
        uid, operator = await self.identity(auth)
        contract = await self.read("Contracts", reference(data.get("contractId")))
        role, recipient = data.get("role"), reference(data.get("recipientUid", uid))
        require(operator or recipient == uid, "Only check your own payout status.", "permission-denied")
        if role == "mine" and recipient == uid:
            role = "broker" if recipient == contract.get("brokerUid") else "owner"
        assigned = ((role == "broker" and recipient == contract.get("brokerUid")) or
                    (role == "owner" and any(row["uid"] == recipient for row in contract.get("owners", []))))
        require(contract.get("mode") == "test" and assigned, "No matching Test role.", "permission-denied")
        key = digest([recipient, role])
        destination = await self.read("Beneficiaries", key)
        state = "not_linked"
        if destination:
            require(destination.get("recipientUid") == recipient and destination.get("role") == role
                    and destination.get("synthetic") is True and destination.get("mode") == "test",
                    "Destination does not match this Test role.")
            if not destination.get("accountId"):
                if destination.get("state") == "route_access_denied":
                    raise RouteAccessDenied()
                state = "onboarding_pending"
            elif destination.get("kind") == "legacy_test_fixture":
                state = "fixture_only"
            else:
                verified = await self.verify_beneficiary(key)
                state = "test_verified" if verified["ready"] else "provider_review"
        return {"mode": "test", "role": role, "bankVerification": state,
                "ready": state == "test_verified", "liveEnabled": False}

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
        if "checkOnly" in record(data):
            require(data["checkOnly"] is True, "Invalid bank check.", "invalid-argument")
            return await self.check_bank(auth, data)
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
            try:
                account = await self.provider.create_test_account(value["operationId"], role)
            except RouteAccessDenied:
                # A concurrent success always wins. Store no raw provider response.
                async def denied(tx):
                    current = record(await tx.get(path("Beneficiaries", id)))
                    if current.get("operationId") == operation and not current.get("accountId"):
                        tx.update(path("Beneficiaries", id), {
                            "state": "route_access_denied", "ready": False, "updatedAtMs": self.now()})
                await self.store.transaction(denied)
                raise
            require(account.get("type") == "route", "Provider did not create a Route destination.")
            account_id = reference(account.get("id"))
            product_id = reference(record(account.get("product_config")).get("id"))
            async def assign(tx):
                current = record(await tx.get(path("Beneficiaries", id)))
                claim = record(await tx.get(path("BeneficiaryClaims", account_id)))
                require(not claim or claim.get("recipientUid") == recipient, "Provider account belongs to another app identity.")
                require(current.get("operationId") == operation and
                        (not current.get("accountId") or current["accountId"] == account_id),
                        "Beneficiary identity changed.")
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
        if not value.get("accountId") and value.get("state") == "route_access_denied":
            raise RouteAccessDenied()
        require(value.get("accountId"), "Test destination onboarding is incomplete.")
        if value.get("kind") == "legacy_test_fixture":
            require(value.get("evidenceExpiresAtMs", 0) > self.now(),
                    "Refresh the operator's Test-only sandbox fixture evidence.")
        else:
            require(value.get("productId"), "Test Route product is not linked yet.")
        account = await self.provider.account(value["accountId"])
        if value.get("kind") == "legacy_test_fixture":
            require(account.get("id") == value["accountId"] and account.get("type") == "route" and
                    account.get("status") == "created" and value.get("evidenceExpiresAtMs", 0) > self.now(),
                    "Refresh the operator's Test-only sandbox fixture evidence.")
            return value
        product = await self.provider.product(value["accountId"], value["productId"])
        require(account.get("id") == value["accountId"] and account.get("type") == "route" and
                product.get("id") == value["productId"] and product.get("account_id") == value["accountId"]
                and product.get("product_name") == "route", "Account/product identity mismatch.")
        bank_verified = verified_route_bank(product)
        ready = account.get("status") == "created" and product.get("activation_status") == "activated" and bank_verified
        async def update(tx):
            current = record(await tx.get(path("Beneficiaries", id)))
            require(all(current.get(field) == value.get(field) for field in
                        ("recipientUid", "role", "accountId", "productId", "mode", "synthetic", "kind")),
                    "The payout destination changed. Verify again.")
            changes = {"ready": ready, "state": "ready" if ready else "provider_review",
                       "bankVerification": "test_verified" if ready else "provider_review",
                       "updatedAtMs": self.now()}
            tx.update(path("Beneficiaries", id), changes)
            return {**current, **changes}
        return await self.store.transaction(update)
