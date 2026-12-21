"""Actual Firestore transaction/queue/projection acceptance on local emulators."""

import asyncio
import os
import uuid

import pytest
from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore_v1 import AsyncClient

from backend.domain.payments.finance.service import FinanceService
from backend.infrastructure.firebase.firestore import Database
from backend.infrastructure.repositories.finance_records import FinanceRepository
from unit.test_finance import NOW, Provider, auth, terms


async def test_native_finance_capture_transfer_refund_and_private_projection():
    assert os.environ.get("FIRESTORE_EMULATOR_HOST", "").startswith("127.0.0.1:")
    assert os.environ.get("GCLOUD_PROJECT", "").startswith("demo-")
    client = AsyncClient(project="demo-trustkeyper-finance-native", credentials=AnonymousCredentials())
    uid = "synthetic_operator_" + uuid.uuid4().hex
    await client.document("tk2FinanceOperators/" + uid).set({"mode": "test", "enabled": True})
    service = FinanceService(FinanceRepository(Database(client)), Provider(), now=lambda: NOW)
    operator, payer = auth(uid), auth('tenant')
    agreement = await service.create_contract(operator, {"requestId": "native_contract", "contract": terms()})
    await service.credit_test_reserve(operator, {"requestId": "native_budget", "amountPaise": 100000, "acknowledgeSyntheticBudget": True})
    for recipient, role in (("owner", "owner"), ("owner2", "owner"), ("broker", "broker")):
        await service.onboard(operator, {"requestId": "native_bank", "contractId": agreement['id'], "recipientUid": recipient, "role": role})
    created = await service.create_invoice(payer, {'requestId': 'native_invoice', 'contractId': agreement['id'], 'purpose': 'rent', 'periods': ['2026-12']})
    await asyncio.gather(*[service.begin(payer, {'invoiceId': created['id']}) for _ in range(4)])
    invoice = await service.read('Invoices', created['id'])
    await service.capture(invoice['id'], service.provider.capture(invoice))
    assert await service.store.due(NOW, 5)
    await service.process_due()
    assert service.provider.posts['transfer'] == 2
    projection = (await client.document(f"tk2FinanceViews/owner/invoices/{invoice['id']}").get()).to_dict()
    assert len(projection['transfers']) == 1
    assert 'gatewayPaymentId' not in projection and 'payerUid' not in projection
    await service.request_refund(operator, {'invoiceId': invoice['id'], 'requestId': 'native_refund',
        'reason': 'Native emulator full refund', 'components': {'0': 100000, '1': 10000, '2': 200000}})
    result = await service.status(payer, {'invoiceId': invoice['id']})
    assert result['status'] == 'refunded' and result['refundedPaise'] == 310000
    assert service.provider.posts['order'] == 1 and service.provider.posts['reversal'] == 2
    assert sum((await service.read('Invoices', invoice['id']))['retained'].values()) == 0
    client.close()
