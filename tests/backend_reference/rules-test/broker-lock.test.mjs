import { readFile } from 'node:fs/promises';
import { after, before, test } from 'node:test';
import { assertFails, assertSucceeds, initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { doc, setDoc, updateDoc, getDoc, serverTimestamp, writeBatch } from 'firebase/firestore';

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

test('agreement tools need both approvals and cannot use a forged or replaced bank', async () => {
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
});

test('one phone sign-in opens everyday tools, but inviting a house owner needs a UPI ID or bank', async () => {
  const id = 'new-broker';
  const db = env.authenticatedContext(id, {phone_number: '+919000000124', firebase: {sign_in_provider: 'phone'}}).firestore();
  const beneficiary = 'tkLiveBeneficiaries/' + id;
  const home = doc(db, 'tk2Listings/new-home');
  const tenant = doc(db, 'tk2Brokers/' + id + '/tenants/one');
  const row = () => ({deleted: false, updatedAt: serverTimestamp(), data: {id: 'one', name: 'Tenant', phone: '9000000125'}});
  const invite = doc(db, 'tk2Invites/Owner000000000000002');
  const sent = {brokerUid: id, recipient: '+919000000126', brokerName: 'Broker', houseName: 'Flat', createdAt: serverTimestamp()};
  const book = doc(db, 'tk2Playbooks/society');
  await assertFails(setDoc(home, {id: 'new-home', brokerUid: id, active: true, fee: 100, t: 'Flat'}));
  await seed('users/' + id, {roles: ['broker'], phone: '+919000000124'});
  await assertSucceeds(setDoc(doc(db, 'tk2Brokers/' + id), {name: 'Broker'}));
  await assertSucceeds(setDoc(home, {id: 'new-home', brokerUid: id, active: true, fee: 100, t: 'Flat'}));
  await assertSucceeds(setDoc(tenant, row()));
  await assertFails(setDoc(doc(db, 'tk2Listings/other'), {id: 'other', brokerUid: uid, active: true, fee: 100, t: 'Flat'}));
  await assertFails(setDoc(invite, sent));
  await assertFails(setDoc(book, {brokerUid: id, checked: false, steps: []}));
  await assertFails(setDoc(doc(db, beneficiary), {...bank, uid: id}));
  await seed(beneficiary, {...bank, uid: id, approved: false});
  await assertFails(setDoc(invite, sent));
  await seed(beneficiary, {...bank, uid: id});
  await assertSucceeds(setDoc(invite, sent));
  await seed(beneficiary, {...bank, uid: id, approved: false});
  const own = doc(db, 'tk2Brokers/' + id);
  const second = doc(db, 'tk2Invites/Owner000000000000003');
  await assertFails(setDoc(book, {brokerUid: id, checked: false, steps: []}));
  await assertSucceeds(setDoc(own, {name: 'Broker', account: {payout: {primary: '', methods: []}}}));
  await assertFails(setDoc(second, sent));
  await assertSucceeds(setDoc(own, {name: 'Broker', account: {payout: {primary: 'u', methods: [{id: 'u', type: 'upi', upiId: 'asha@ybl'}]}}}));
  await assertSucceeds(setDoc(second, sent));
  await assertSucceeds(setDoc(book, {brokerUid: id, checked: false, steps: []}));
  await assertFails(setDoc(doc(db, 'tk2Invites/Owner000000000000004'), {...sent, brokerUid: uid}));
  for (const change of [{paused: true}, {approvalStatus: 'rejected'}, {roles: ['owner']}]) {
    await seed('users/' + id, {roles: ['broker'], phone: '+919000000124', ...change});
    await assertFails(setDoc(tenant, row()));
    await assertFails(getDoc(doc(db, 'tk2Brokers/' + id)));
  }
});

test('an email code alone opens everyday tools, and the phone can be added later', async () => {
  const id = 'email-broker', email = 'asha@example.org';
  const claims = {email, email_verified: true, trustkeyper_email_otp: true, firebase: {sign_in_provider: 'custom'}};
  const as = change => env.authenticatedContext(id, {...claims, ...change}).firestore();
  const db = as({});
  const profile = doc(db, 'users/' + id);
  const row = () => ({deleted: false, updatedAt: serverTimestamp(), data: {id: 'one', name: 'Tenant', phone: '9000000125'}});
  const path = 'tk2Brokers/' + id + '/tenants/one';
  await assertFails(setDoc(doc(as({email_verified: false}), 'users/' + id), {displayName: 'Asha', email, phone: '', roles: ['broker']}));
  await assertSucceeds(setDoc(profile, {displayName: 'Asha', email, phone: '', roles: ['broker']}));
  await assertSucceeds(setDoc(doc(db, 'tk2Brokers/' + id), {name: 'Asha'}));
  await assertSucceeds(setDoc(doc(db, path), row()));
  await assertFails(setDoc(doc(as({trustkeyper_email_otp: false}), path), row()));
  await assertFails(setDoc(doc(as({email_verified: false}), path), row()));
  await assertFails(setDoc(doc(as({firebase: {sign_in_provider: 'password'}}), path), row()));
  await assertFails(setDoc(doc(db, 'tk2Brokers/' + uid + '/tenants/one'), row()));
  const linked = as({phone_number: '+919000000127'});
  await assertSucceeds(updateDoc(doc(linked, 'users/' + id), {phone: '+919000000127'}));
  await assertSucceeds(setDoc(doc(linked, path), row()));
});

test('approved broker can onboard a tenant and share an owner property without exposing submitted data', async () => {
  const broker = env.authenticatedContext(uid).firestore();
  const guest = env.unauthenticatedContext().firestore();
  const phone = '+919000000123';
  const owner = env.authenticatedContext('house-owner', {phone_number: phone, firebase: {sign_in_provider: 'phone'}}).firestore();
  await seed('users/' + uid, {roles: ['broker'], approvalStatus: 'approved'});
  await seed('tkLiveBeneficiaries/' + uid, bank);
  await seed('tk2AdminBrokers/' + uid, {moneyPaused: false});
  const link = 'tk2TenantLinks/Form0000000000000001';
  await assertSucceeds(setDoc(doc(broker, link), {brokerUid: uid, name: 'Tenant', phone, status: 'waiting'}));
  await assertSucceeds(getDoc(doc(guest, link)));
  const answers = {answers: {name: 'Tenant', budget: 20000}, status: 'filled', filledAt: serverTimestamp()};
  await assertSucceeds(updateDoc(doc(guest, link), answers));
  await assertFails(updateDoc(doc(guest, link), answers));
  await assertFails(getDoc(doc(guest, link)));
  await assertSucceeds(getDoc(doc(broker, link)));
  const inviteId = 'Owner000000000000001';
  const invite = 'tk2Invites/' + inviteId;
  await assertSucceeds(setDoc(doc(broker, invite), {brokerUid: uid, recipient: phone, brokerName: 'Broker', houseName: 'Flat', createdAt: serverTimestamp()}));
  await assertFails(getDoc(doc(guest, invite)));
  await assertSucceeds(updateDoc(doc(owner, invite), {ownerUid: 'house-owner', ownerName: 'Owner', updatedAt: serverTimestamp()}));
  const id = 'OwnerHome';
  const shared = {brokerUid: uid, ownerUid: 'house-owner', inviteId};
  const batch = writeBatch(owner);
  batch.set(doc(owner, 'tk2Listings/' + id), {...shared, id, t: 'Flat', active: true, fee: 150});
  batch.set(doc(owner, 'tk2Private/' + id), {...shared, listing: {id}, ownerAnswers: {ownerName: 'Owner'}});
  batch.update(doc(owner, invite), {listingId: id, updatedAt: serverTimestamp()});
  await assertSucceeds(batch.commit());
  await assertSucceeds(getDoc(doc(guest, 'tk2Listings/' + id)));
  await assertFails(getDoc(doc(guest, 'tk2Private/' + id)));
  await assertSucceeds(getDoc(doc(broker, 'tk2Private/' + id)));
  const home = doc(broker, 'tk2Listings/' + id);
  await assertFails(updateDoc(home, {fee: 1}));
  await assertSucceeds(updateDoc(home, {fee: 10}));
  await assertSucceeds(updateDoc(home, {fee: 0}));
  await assertFails(setDoc(doc(owner, 'tk2Visits/forged'), {listingId: id, status: 'done'}));
  await seed('tk2Listings/legacy', {brokerUid: uid, title: 'Earlier listing', fee: 10, active: true});
  await assertFails(setDoc(doc(broker, 'tk2Listings/legacy'), {brokerUid: uid, id: 'legacy', fee: 10, active: true}));
});
