import { getApps, initializeApp } from 'firebase-admin/app';
import { FieldValue, getFirestore } from 'firebase-admin/firestore';
import { getStorage } from 'firebase-admin/storage';
import { HttpsError, onCall, onRequest } from 'firebase-functions/v2/https';
import { createTk2FileFinalizer, createTk2Service, Tk2Error, tk2PreviewId, tk2PreviewPage, tk2PreviewTags } from './tk2.js';

if (getApps().length === 0) initializeApp();

function tk2Store() {
  const database = getFirestore();
  return {
    transaction: handler => database.runTransaction(transaction => handler({
      get: async path => (await transaction.get(database.doc(path))).data(),
      update: (path, data) => transaction.update(database.doc(path), { ...data, updatedAt: FieldValue.serverTimestamp() }),
    })),
  };
}
export const tk2ConfirmVisit = onCall({ region: 'asia-south1', invoker: 'public', maxInstances: 5, timeoutSeconds: 20 }, async request => {
  try {
    return await createTk2Service({ store: tk2Store() }).confirmVisit(request.auth, request.data);
  } catch (error) {
    if (error instanceof Tk2Error) throw new HttpsError(error.code, error.message);
    throw new HttpsError('internal', 'The visit could not be confirmed. Try again.');
  }
});

export const tk2FinalizeFile = onCall({ region: 'asia-south1', invoker: 'public', maxInstances: 5, timeoutSeconds: 60 }, async request => {
  try {
    const database = getFirestore();
    const finalize = createTk2FileFinalizer({
      getRecord: async path => (await database.doc(path).get()).data(),
      bucket: getStorage().bucket(),
    });
    return await finalize(request.auth, request.data?.path);
  } catch (error) {
    if (error instanceof Tk2Error) throw new HttpsError(error.code, error.message);
    throw new HttpsError('internal', 'The file could not be saved. Try again.');
  }
});

const TK2_SITE = 'https://trustkeyper-tk2-staging.web.app';
let indexCache = { html: '', at: 0 };

async function tk2IndexHtml() {
  if (indexCache.html && Date.now() - indexCache.at < 5 * 60 * 1000) return indexCache.html;
  const response = await fetch(`${TK2_SITE}/index.html`);
  if (!response.ok) throw new Error(`index.html ${response.status}`);
  indexCache = { html: await response.text(), at: Date.now() };
  return indexCache.html;
}

/// Hosting sends /p/** here (firebase.tk2.json): the web app page with this
/// house's preview tags. Read-only; public fields only.
export const tk2Preview = onRequest({ region: 'asia-south1', invoker: 'public', maxInstances: 5, timeoutSeconds: 15, memory: '256MiB' }, async (request, response) => {
  const id = tk2PreviewId(request.path);
  let listing = null;
  try {
    if (id) listing = (await getFirestore().doc(`tk2Listings/${id}`).get()).data() ?? null;
  } catch {
    listing = null;
  }
  const tags = tk2PreviewTags(listing, `${TK2_SITE}${request.path}`);
  try {
    const page = tk2PreviewPage(await tk2IndexHtml(), tags);
    response.set('Cache-Control', 'public, max-age=60, s-maxage=300').type('html').send(page);
  } catch {
    // Web app page unreachable: tags plus a hop to the same house by its id.
    const target = id ? `/#l-${id}` : '/';
    response
      .set('Cache-Control', 'no-cache')
      .type('html')
      .send(`<!DOCTYPE html><html><head>\n    ${tags}\n    <meta http-equiv="refresh" content="0; url=${target}"></head><body><a href="${target}">Open</a></body></html>`);
  }
});
