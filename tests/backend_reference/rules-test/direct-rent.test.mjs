import test, { before, after } from 'node:test';
import { readFile } from 'node:fs/promises';
import { initializeTestEnvironment, assertFails } from '@firebase/rules-unit-testing';
import { collection, deleteDoc, doc, getDoc, getDocs, query, setDoc, updateDoc, where } from 'firebase/firestore';

let environment;
const collections = ['tkRentConfig', 'tkRentPayees', 'tkRentLeases', 'tkRentInvoices', 'tkRentAttempts', 'tkRentReferences', 'tkRentAudit'];

before(async () => {
  environment = await initializeTestEnvironment({ projectId: 'demo-trustkeyper-rules',
    firestore: { rules: await readFile(new URL('../../../database/firestore.rules', import.meta.url), 'utf8') } });
  await environment.withSecurityRulesDisabled(async (context) => {
    const db = context.firestore();
    await setDoc(doc(db, 'users/admin-person'), { roles: ['admin'] });
    for (const name of collections) {
      await setDoc(doc(db, `${name}/one`), { ownerPhone: '+919000000001', tenantPhones: ['+919000000011'], upiId: 'demo@examplebank' });
    }
  });
});
after(() => environment.cleanup());

const people = { owner: '+919000000001', tenant: '+919000000011', stranger: '+919000000099', 'admin-person': '+919000000090' };
for (const [uid, phone] of Object.entries(people)) {
  test(`${uid} cannot read or change direct rent records from the app`, async () => {
    const db = environment.authenticatedContext(uid, { phone_number: phone, firebase: { sign_in_provider: 'phone' } }).firestore();
    for (const name of collections) {
      await assertFails(getDoc(doc(db, `${name}/one`)));
      await assertFails(getDocs(query(collection(db, name), where('ownerPhone', '==', phone))));
      await assertFails(updateDoc(doc(db, `${name}/one`), { state: 'paid' }));
      await assertFails(setDoc(doc(db, `${name}/new`), { state: 'active' }));
      await assertFails(deleteDoc(doc(db, `${name}/one`)));
    }
  });
}
test('signed out visitors see nothing', async () => {
  const db = environment.unauthenticatedContext().firestore();
  for (const name of collections) await assertFails(getDoc(doc(db, `${name}/one`)));
});
