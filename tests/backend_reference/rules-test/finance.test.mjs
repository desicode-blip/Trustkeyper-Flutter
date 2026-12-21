import { readFile } from 'node:fs/promises';
import { before, after, test } from 'node:test';
import { assertFails, assertSucceeds, initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { doc, getDoc, setDoc, updateDoc } from 'firebase/firestore';

let env;
const projectId = 'demo-trustkeyper-finance-rules';
const phone = { phone_number: '+919000009000', firebase: { sign_in_provider: 'phone' } };
const db = (uid, claims = phone) => env.authenticatedContext(uid, claims).firestore();
const originals = ['Operators', 'Config', 'Contracts', 'Invoices', 'FirstPayments', 'Charges', 'Orders', 'Captures',
  'Beneficiaries', 'BeneficiaryClaims', 'Transfers', 'TransferClaims', 'Refunds', 'RefundClaims', 'Reversals', 'Audit', 'Treasury', 'Queue'];

before(async () => {
  env = await initializeTestEnvironment({ projectId, firestore: { host: '127.0.0.1', port: 8080,
    rules: await readFile(process.env.TRUSTKEYPER_FINANCE_RULES_FILE || new URL('../../../database/firestore.rules', import.meta.url), 'utf8') } });
  await env.withSecurityRulesDisabled(async context => {
    for (const collection of originals) await setDoc(doc(context.firestore(), `tk2Finance${collection}/fixture`), { mode: 'test', enabled: true });
    await setDoc(doc(context.firestore(), 'tk2FinanceViews/tenant/invoices/private'), { mode: 'test', amountPaise: 13701 });
    await setDoc(doc(context.firestore(), 'tk2FinanceContractViews/tenant/contracts/private'), { mode: 'test', title: 'Private Test contract' });
  });
});
after(async () => env?.cleanup());

test('every financial original and operator grant rejects client reads and writes', async () => {
  for (const collection of originals) {
    for (const uid of ['operator', 'tenant', 'owner', 'broker']) {
      await assertFails(getDoc(doc(db(uid), `tk2Finance${collection}/fixture`)));
      await assertFails(setDoc(doc(db(uid), `tk2Finance${collection}/injected`), { enabled: true, mode: 'test', amountPaise: 1 }));
    }
  }
});

test('only the verified account reads its own private finance projections', async () => {
  for (const path of ['tk2FinanceViews/tenant/invoices/private', 'tk2FinanceContractViews/tenant/contracts/private']) {
    await assertSucceeds(getDoc(doc(db('tenant'), path)));
    await assertFails(getDoc(doc(db('other'), path)));
    await assertFails(getDoc(doc(db('tenant', {}), path)));
    await assertFails(updateDoc(doc(db('tenant'), path), { amountPaise: 1 }));
    await assertFails(setDoc(doc(db('tenant'), path), { mode: 'test' }));
  }
});
