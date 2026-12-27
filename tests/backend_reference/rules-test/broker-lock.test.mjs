import { readFile } from 'node:fs/promises';
import { after, before, test } from 'node:test';
import { assertFails, assertSucceeds, initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { doc, setDoc, updateDoc, getDoc } from 'firebase/firestore';

const projectId = 'demo-trustkeyper-rules';
let env;
const uid = 'broker-lock';
const bank = { uid, role: 'broker', mode: 'live', approved: true, ownershipVerified: true,
  accountId: 'acc_Example', productId: 'acc_prd_Example', settlementAccountId: 'sa_Example' };
const seed = (path, data) => env.withSecurityRulesDisabled(ctx => setDoc(doc(ctx.firestore(), path), data));

before(async () => {
  const source = await readFile(new URL('../../../database/firestore.rules', import.meta.url), 'utf8');
  // Emulate the production audience using only a local demo project.
  const rules = source.replace("== 'trustkeyper';", "== '" + projectId + "';");
  env = await initializeTestEnvironment({ projectId, firestore: { host: '127.0.0.1', port: 8080, rules } });
  await env.clearFirestore();
});
after(async () => { await env?.cleanup(); });

test('broker tools need both approvals and cannot use a forged or replaced bank', async () => {
  const db = env.authenticatedContext(uid).firestore();
  const profile = { roles: ['broker'], approvalStatus: 'approved', bankAccountLast4: '0000' };
  const property = doc(db, 'properties/locked');
  const draft = { brokerUid: uid, participantUids: [uid] };
  const link = doc(db, 'tk2Listings/locked');
  const listing = { id: 'locked', brokerUid: uid, active: true, fee: 100, t: 'Test property' };
  const path = 'tkLiveBeneficiaries/' + uid;
  await seed('users/' + uid, profile);
  await assertSucceeds(getDoc(doc(db, 'users/' + uid)));
  await assertFails(setDoc(doc(db, path), bank));
  await assertFails(setDoc(property, draft));
  await assertFails(setDoc(link, listing));
  for (const change of [{ uid: 'other' }, { mode: 'test' }, { approved: false }, { ownershipVerified: false }, { productId: '' }, { verificationSuspended: true }]) {
    await seed(path, { ...bank, ...change });
    await assertFails(setDoc(property, draft));
  }
  const legacy = { ...bank, legacyBankId: 'ba_Synthetic', pennySubmittedAt: 1800000000, pennyBinding: 'b'.repeat(64) };
  delete legacy.settlementAccountId;
  await assertFails(setDoc(doc(db, path), legacy));
  for (const change of [{ settlementAccountId: 'sa_Mixed' }, { pennyBinding: '' }, { pennySubmittedAt: 0 },
    { legacyBankId: 'sa_Wrong' }, { verificationSuspended: true }, { approved: false }]) {
    await seed(path, { ...legacy, ...change });
    await assertFails(setDoc(property, draft));
  }
  await seed(path, legacy);
  await assertSucceeds(setDoc(property, draft));
  await assertFails(getDoc(doc(db, path)));
  await seed(path, bank);
  await seed('users/' + uid, { ...profile, approvalStatus: 'pending' });
  await assertFails(setDoc(property, draft));
  await seed('users/' + uid, profile);
  await assertSucceeds(setDoc(property, draft));
  await assertSucceeds(setDoc(link, listing));
  await assertFails(getDoc(doc(db, path)));
  await seed('tk2AdminBrokers/' + uid, { moneyPaused: true });
  await assertFails(updateDoc(property, { address: 'Blocked' }));
  await assertFails(updateDoc(link, { fee: 200 }));
});
