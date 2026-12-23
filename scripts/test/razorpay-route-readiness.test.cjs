const assert = require('node:assert/strict');
const test = require('node:test');
const { inspect, options, stagingCredentials, PROJECT, VISIT_WEBHOOK, VISIT_EVENTS, RENT_WEBHOOK, RENT_EVENTS, FINANCE_WEBHOOK, FINANCE_EVENTS } = require('../verify-razorpay-route-test.cjs');
const credentials = { keyId: 'rzp_test_SyntheticOnly', keySecret: 'synthetic-secret-not-a-real-key' };
const capabilityArguments = [`--project=${PROJECT}`, '--capabilities-only'];
const destinationArguments = [`--project=${PROJECT}`, '--linked-account=acc_SyntheticOwner', '--product=acc_prd_SyntheticOwner'];
const accountArguments = [`--project=${PROJECT}`, '--account-only', '--linked-account=acc_SyntheticOwner'];
const rentHook = { url: RENT_WEBHOOK, active: true, events: RENT_EVENTS };

const financeHook = { url: FINANCE_WEBHOOK, active: true, events: FINANCE_EVENTS };
const visitHook = { url: VISIT_WEBHOOK, active: true, events: VISIT_EVENTS };

function fixture({ hooks, status = 200, readiness, body } = {}) {
  const calls = [];
  const dependencies = {
    loadCredentials: async () => credentials,
    fetcher: async (url, request) => {
      calls.push({ url, request });
      return { ok: status === 200, status, json: async () => body ?? (url.includes('/webhooks') ? {
        items: hooks ?? [{ url: VISIT_WEBHOOK, active: true, events: Object.fromEntries(VISIT_EVENTS.map(name => [name, true])),
          secret: 'synthetic-provider-secret', contact: 'private-contact-not-for-output' }, rentHook, financeHook],
      } : { entity: 'collection', items: [{ recipient: 'acc_Unrelated', notes: { private: 'do-not-print' } }] }) };
    },
    routeProvider: () => ({ linkedAccount: async (...args) => {
      calls.push({ method: 'linkedAccount', args });
      return readiness ?? { id: 'acc_SyntheticOwner', type: 'route', email: 'do-not-print', bank: 'do-not-print' };
    }, readiness: async (...args) => {
      calls.push({ method: 'readiness', args });
      return readiness ?? { accountId: 'acc_SyntheticOwner', productId: 'acc_prd_SyntheticOwner', mode: 'test', activationStatus: 'activated', ready: true, bankVerified: true, bank: 'do-not-print' };
    } }),
  };
  return { calls, dependencies };
}

test('production, malformed, duplicate and ambiguous arguments stop before any credential access', async () => {
  let credentialReads = 0;
  for (const args of [[], ['--project=trustkeyper', '--capabilities-only'], [...capabilityArguments, '--project=trustkeyper'],
    [...capabilityArguments, '--linked-account=acc_X'], [...destinationArguments, '--capabilities-only'],
    [`--project=${PROJECT}`, '--linked-account=../unsafe', '--product=acc_prd_X'],
    [...capabilityArguments, '--live'], [...capabilityArguments, '--capabilities-only'],
    [`--project=${PROJECT}`, '--linked-account=acc_X'], [...accountArguments, '--product=acc_prd_X'],
    [...accountArguments, '--capabilities-only'], [`--project=${PROJECT}`, '--account-only']]) {
    await assert.rejects(inspect(args, { loadCredentials: () => { credentialReads++; } }));
  }
  assert.equal(credentialReads, 0);
  assert.equal(options(capabilityArguments).project, PROJECT);
});

test('live or malformed credentials stop before any provider request', async () => {
  const { dependencies, calls } = fixture();
  for (const value of [{ ...credentials, keyId: 'rzp_live_SyntheticOnly' }, { ...credentials, keySecret: '' }]) {
    await assert.rejects(inspect(capabilityArguments, { ...dependencies, loadCredentials: async () => value }));
  }
  assert.equal(calls.length, 0);
});

test('capability check uses bounded GETs only and excludes all unrelated provider data', async () => {
  const { dependencies, calls } = fixture();
  const result = await inspect(capabilityArguments, dependencies);
  assert.equal(result.checksPassed, true);
  assert.equal(result.destination.assessed, false);
  assert.equal(result.liveReadinessAssessed, false);
  assert.equal(result.applicationPayoutWorkflowAssessed, false);
  assert.equal(calls.length, 2);
  for (const { url, request } of calls) {
    assert.ok(url.startsWith('https://api.razorpay.com/v1/'));
    assert.equal(request.method, 'GET');
    assert.equal(request.body, undefined);
    assert.ok(request.signal instanceof AbortSignal);
  }
  assert.doesNotMatch(JSON.stringify(result), /SyntheticOnly|synthetic-secret|provider-secret|private-contact|acc_Unrelated|do-not-print/);
});

test('approved account pair uses only provider readiness and whitelists its response', async () => {
  const { dependencies, calls } = fixture();
  const result = await inspect(destinationArguments, dependencies);
  assert.equal(result.destination.ready, true);
  assert.equal(result.destination.bankVerified, true);
  assert.doesNotMatch(JSON.stringify(result), /acc_SyntheticOwner|acc_prd_SyntheticOwner/);
  assert.equal(result.checksPassed, true);
  assert.deepEqual(calls[2], { method: 'readiness', args: ['acc_SyntheticOwner', 'acc_prd_SyntheticOwner'] });
  assert.doesNotMatch(JSON.stringify(result), /do-not-print/);
});

test('mismatched, unactivated or live destination response never passes', async () => {
  for (const change of [{ accountId: 'acc_Other' }, { productId: 'acc_prd_Other' }, { mode: 'live' }, { ready: false }, { bankVerified: false }, { bankVerified: undefined },
    { activationStatus: 'needs_clarification' }, { activationStatus: undefined }]) {
    const { dependencies } = fixture({ readiness: { accountId: 'acc_SyntheticOwner', productId: 'acc_prd_SyntheticOwner',
      mode: 'test', activationStatus: 'activated', ready: true, bankVerified: true, ...change } });
    assert.equal((await inspect(destinationArguments, dependencies)).checksPassed, false);
  }
});

test('missing, disabled, duplicate or incomplete staging webhook never passes', async () => {
  for (const hooks of [[], [{ url: VISIT_WEBHOOK, active: false, events: VISIT_EVENTS }],
    [{ url: VISIT_WEBHOOK, active: true, events: ['payment.captured'] }],
    [1, 2].map(() => ({ url: VISIT_WEBHOOK, active: true, events: VISIT_EVENTS })),
    [{ url: 'https://example.invalid/unrelated', active: true, events: VISIT_EVENTS }]]) {
    const { dependencies } = fixture({ hooks: [...hooks, rentHook, financeHook] });
    assert.equal((await inspect(capabilityArguments, dependencies)).checksPassed, false);
  }
});

test('array webhook events and integer active state are accepted', async () => {
  const { dependencies } = fixture({ hooks: [{ url: VISIT_WEBHOOK, active: 1, events: VISIT_EVENTS }, rentHook, financeHook] });
  assert.equal((await inspect(capabilityArguments, dependencies)).checksPassed, true);
});

test('rent webhook missing or incomplete never passes overall readiness', async () => {
  for (const extra of [[], [{ ...rentHook, events: ['payment.captured'] }], [{ ...rentHook, active: false }], [rentHook, rentHook]]) {
    const { dependencies } = fixture({ hooks: [{ url: VISIT_WEBHOOK, active: true, events: VISIT_EVENTS }, financeHook, ...extra] });
    const result = await inspect(capabilityArguments, dependencies);
    assert.equal(result.visitWebhook.ready, true);
    assert.equal(result.rentWebhook.ready, false);
    assert.equal(result.checksPassed, false);
  }
});

test('finance requires one active endpoint with all reconciliation events', async () => {
  for (const extra of [[], [financeHook, financeHook], [{ ...financeHook, active: false }],
    ...FINANCE_EVENTS.map(event => [{ ...financeHook, events: FINANCE_EVENTS.filter(other => event !== other) }])]) {
    const { dependencies } = fixture({ hooks: [visitHook, rentHook, ...extra] });
    const result = await inspect(capabilityArguments, dependencies);
    assert.equal(result.visitWebhook.ready && result.rentWebhook.ready, true);
    assert.equal(result.financeWebhook.ready, false);
    assert.equal(result.checksPassed, false);
  }
});

test('account-only confirms only the Route reference and returns no personal fields', async () => {
  const { dependencies, calls } = fixture();
  const result = await inspect(accountArguments, dependencies);
  assert.equal(result.checksPassed, true);
  assert.equal(result.scope, 'test_account_lookup_only');
  assert.equal(result.destination.accountMatched, true);
  assert.equal(result.destination.ready, false);
  assert.equal(result.destination.productActivationAssessed, false);
  assert.equal(result.destination.bankVerificationAssessed, false);
  assert.equal(result.destination.appIdentityBindingAssessed, false);
  assert.deepEqual(calls[2], { method: 'linkedAccount', args: ['acc_SyntheticOwner'] });
  assert.doesNotMatch(JSON.stringify(result), /do-not-print/);
  for (const readiness of [{ id: 'acc_Other', type: 'route' }, { id: 'acc_SyntheticOwner', type: 'partner' }]) {
    const { dependencies: mismatch } = fixture({ readiness });
    assert.equal((await inspect(accountArguments, mismatch)).checksPassed, false);
  }
});

test('denied, malformed and network responses cannot be reported as ready', async () => {
  for (const value of [{ status: 403 }, { body: {} }, { body: { entity: 'collection', items: 'bad' } }]) {
    const { dependencies } = fixture(value);
    assert.equal((await inspect(capabilityArguments, dependencies)).checksPassed, false);
  }
  const result = await inspect(capabilityArguments, { loadCredentials: async () => credentials,
    fetcher: async () => { throw new Error('private-authentication-details'); } });
  assert.equal(result.checksPassed, false);
  assert.doesNotMatch(JSON.stringify(result), /private-authentication/);
});

test('Secret Manager reads are confined to the staging TEST pair', async () => {
  const calls = [];
  const auth = { getAllAccounts: () => [{ user: { email: 'ajay@trustkeyper.com' }, tokens: { refresh_token: 'synthetic-refresh' } }],
    getAccessToken: async () => ({ access_token: 'synthetic-access' }) };
  const actual = await stagingCredentials({ auth, fetcher: async (url, request) => {
    calls.push({ url, request });
    const value = url.includes('TEST_KEY_ID/') ? credentials.keyId : credentials.keySecret;
    return { ok: true, json: async () => ({ payload: { data: Buffer.from(value).toString('base64') } }) };
  } });
  assert.deepEqual(actual, credentials);
  assert.equal(calls.length, 2);
  for (const { url, request } of calls) {
    assert.match(url, /^https:\/\/secretmanager.googleapis.com\/v1\/projects\/trustkeyper-app-staging\/secrets\/RAZORPAY_TEST_KEY_(ID|SECRET)\/versions\/latest:access$/);
    assert.equal(request.method, 'GET');
    assert.equal(request.body, undefined);
  }
});
