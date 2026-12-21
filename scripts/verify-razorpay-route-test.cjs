// Operator-only, read-only TEST checks. Never enables Route or sends a transfer.
const path = require('node:path');
const os = require('node:os');

const PROJECT = 'trustkeyper-app-staging';
const VISIT_WEBHOOK = `https://asia-south1-${PROJECT}.cloudfunctions.net/tk2RazorpayTestWebhook`;
const VISIT_EVENTS = ['payment.captured', 'order.paid', 'refund.created', 'refund.processed', 'refund.failed'];

function options(argv) {
  const values = {};
  for (const argument of argv) {
    const match = /^(--project|--linked-account|--product)=(.+)$/.exec(argument);
    const name = match?.[1] ?? argument;
    if ((!match && name !== '--capabilities-only') || name in values) {
      throw new Error('Use one explicit staging project and either --capabilities-only or a Linked Account/product pair.');
    }
    values[name] = match?.[2] ?? true;
  }
  if (values['--project'] !== PROJECT) throw new Error(`Only --project=${PROJECT} is supported.`);
  const accountId = values['--linked-account'];
  const productId = values['--product'];
  const capabilitiesOnly = values['--capabilities-only'] === true;
  if (capabilitiesOnly ? accountId || productId :
    !/^acc_[A-Za-z0-9]{1,64}$/.test(accountId ?? '') || !/^acc_prd_[A-Za-z0-9]{1,64}$/.test(productId ?? '')) {
    throw new Error('Choose --capabilities-only, or supply the actual TEST Linked Account and matching Route product IDs.');
  }
  return { project: PROJECT, accountId, productId, capabilitiesOnly };
}

function deploymentAuth() {
  if (process.env.TRUSTKEYPER_FIREBASE_TOOLS_DIR) {
    return require(path.join(process.env.TRUSTKEYPER_FIREBASE_TOOLS_DIR, 'lib/auth.js'));
  }
  const locations = [
    process.env.APPDATA && path.join(process.env.APPDATA, 'npm/node_modules/firebase-tools'),
    path.join(os.homedir(), '.npm-global/lib/node_modules/firebase-tools'),
  ].filter(Boolean);
  try { return require('firebase-tools/lib/auth.js'); } catch {}
  for (const directory of locations) {
    try { return require(path.join(directory, 'lib/auth.js')); } catch {}
  }
  throw new Error('Firebase CLI is unavailable. Set TRUSTKEYPER_FIREBASE_TOOLS_DIR to its installation directory.');
}

async function stagingCredentials({ auth = deploymentAuth(), fetcher = fetch } = {}) {
  const account = auth.getAllAccounts().find(entry => entry.user.email === 'ajay@trustkeyper.com');
  if (!account) throw new Error('The work Firebase account must be signed in.');
  const token = await auth.getAccessToken(account.tokens.refresh_token,
    account.scopes ?? account.tokens.scopes ?? ['https://www.googleapis.com/auth/cloud-platform']);
  async function secret(name) {
    const response = await fetcher(
      `https://secretmanager.googleapis.com/v1/projects/${PROJECT}/secrets/${name}/versions/latest:access`,
      { method: 'GET', headers: { Authorization: `Bearer ${token.access_token}` }, signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw new Error('Staging TEST credential access could not be confirmed.');
    const value = await response.json();
    if (!value.payload?.data) throw new Error('Staging TEST credential is unavailable.');
    return Buffer.from(value.payload.data, 'base64').toString('utf8').trim();
  }
  const [keyId, keySecret] = await Promise.all([secret('RAZORPAY_TEST_KEY_ID'), secret('RAZORPAY_TEST_KEY_SECRET')]);
  return { keyId, keySecret };
}

async function inspect(argv, { loadCredentials = stagingCredentials, fetcher = fetch,
  routeProvider = credentials => require('./python-provider.cjs').provider('route', credentials) } = {}) {
  // Validate before importing CLI auth, reading secrets or contacting any provider.
  const config = options(argv);
  const credentials = await loadCredentials();
  if (!/^rzp_test_[A-Za-z0-9]+$/.test(credentials.keyId ?? '') ||
    typeof credentials.keySecret !== 'string' || credentials.keySecret.length < 20) {
    throw new Error('Only configured TEST credentials are accepted.');
  }
  const headers = { Authorization: 'Basic ' + Buffer.from(`${credentials.keyId}:${credentials.keySecret}`).toString('base64') };
  async function get(endpoint) {
    try {
      const response = await fetcher('https://api.razorpay.com' + endpoint,
        { method: 'GET', headers, signal: AbortSignal.timeout(20000) });
      if (!response.ok) return { http: response.status, value: null };
      const value = await response.json();
      return { http: response.status, value };
    } catch {
      return { http: null, value: null }; // Never forward provider bodies/errors containing personal data.
    }
  }
  const [transfers, webhooks] = await Promise.all([get('/v1/transfers?count=1&skip=0'), get('/v1/webhooks')]);
  const transferApiReadable = transfers.value?.entity === 'collection' && Array.isArray(transfers.value?.items);
  const hooks = Array.isArray(webhooks.value?.items) ? webhooks.value.items : [];
  const matches = hooks.filter(hook => hook.url === VISIT_WEBHOOK);
  const hook = matches.length === 1 ? matches[0] : null;
  const events = Array.isArray(hook?.events) ? hook.events :
    Object.entries(hook?.events ?? {}).filter(([, enabled]) => enabled === true || enabled === 1).map(([name]) => name);
  const missingEvents = VISIT_EVENTS.filter(name => !events.includes(name));
  const webhookReady = matches.length === 1 && (hook.active === true || hook.active === 1) && missingEvents.length === 0;
  let destination;
  if (!config.capabilitiesOnly) {
    const value = await routeProvider(credentials).readiness(config.accountId, config.productId);
    // Whitelist even the Python response. Do not print bank/KYC/provider error fields.
    const activationStatuses = ['activated', 'requested', 'under_review', 'needs_clarification', 'suspended'];
    destination = { accountId: config.accountId, productId: config.productId,
      activationStatus: activationStatuses.includes(value.activationStatus) ? value.activationStatus : 'unknown',
      ready: value.ready === true && value.activationStatus === 'activated' && value.mode === 'test' &&
        value.accountId === config.accountId && value.productId === config.productId };
  }
  return {
    project: PROJECT, mode: 'test', readOnly: true, scope: 'test_provider_checks_only',
    checkedAt: new Date().toISOString(),
    transferApi: { http: transfers.http, readable: transferApiReadable },
    visitWebhook: { http: webhooks.http, matchingConfigurations: matches.length, ready: webhookReady, missingEvents },
    destination: destination ?? { assessed: false, reason: 'Actual approved Linked Account/product IDs required.' },
    checksPassed: transferApiReadable && webhookReady && (config.capabilitiesOnly || destination.ready),
    liveReadinessAssessed: false,
    applicationPayoutWorkflowAssessed: false,
  };
}

module.exports = { options, inspect, stagingCredentials, PROJECT, VISIT_WEBHOOK, VISIT_EVENTS };
if (require.main === module) {
  inspect(process.argv.slice(2)).then(result => {
    process.stdout.write(`${JSON.stringify(result)}\n`);
    process.stdout.write('Read-only TEST checks only; this does not certify live payments, beneficiary ownership or application payouts.\n');
    if (!result.checksPassed) process.exitCode = 1;
  }).catch(() => {
    // No exception text: SDK/auth/provider errors can contain credentials or personal data.
    process.stderr.write(`Route check stopped. Use --project=${PROJECT} with --capabilities-only or --linked-account=acc_ID --product=acc_prd_ID. Check private TEST credential access and provider permissions.\n`);
    process.exitCode = 1;
  });
}
