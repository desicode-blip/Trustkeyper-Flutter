// Network maintenance. Only the explicit live-read operation contacts Razorpay.
const { isIPv4 } = require('node:net');
const { setTimeout: sleep } = require('node:timers/promises');
const STAGING = 'trustkeyper-app-staging';
const PRODUCTION = 'trustkeyper';
const REGION = 'asia-south1';
const NAME = 'tk-razorpay-egress';
const MASK = 'serviceConfig.directVpcNetworkInterface,serviceConfig.directVpcEgress';
const ALL = 'VPC_EGRESS_ALL_TRAFFIC';
const rent = ['beginRentPayment', 'confirmRentPayment', 'reconcileRentPayment', 'razorpayTestWebhook'];
const calls = {
  [STAGING]: [...rent, 'tk2BeginVisitPayment', 'tk2ConfirmVisitPayment', 'tk2VisitPaymentStatus',
    'tk2CancelVisit', 'tk2RazorpayTestWebhook', ...['Onboard', 'BindSandbox', 'SeedScenario',
      'Begin', 'Confirm', 'Process', 'Refund', 'RetryRefund', 'RetryTransfer', 'AdoptVisit',
      'Webhook', 'Reconcile'].map(action => 'tk2Finance' + action)],
  [PRODUCTION]: [...rent, 'readRouteTestPayout', 'prepareRouteTestPayout', 'releaseRouteTestPayout',
    'reverseRouteTestPayout', 'refundRouteTestPayment', 'razorpayRouteTestWebhook',
    'sendRouteTestPayout', 'reconcileRouteTestPayout'],
};
// These handlers share keys with payment handlers but do not call the provider.
const local = {
  [STAGING]: ['quoteRentPayment', 'tk2AbandonVisitPayment', 'tk2FinanceCatalog', 'tk2FinanceCreateContract',
    'tk2FinanceCreateInvoice', 'tk2FinanceList', 'tk2FinanceReserve', 'tk2FinanceStatus'],
  [PRODUCTION]: ['quoteRentPayment'],
};

function check(value, message) {
  if (!value) throw new Error(message);
}
function inventory(project, list) {
  const targets = [...calls[project]];
  if (project === PRODUCTION) {
    for (const name of ['tkLiveVisits', 'tkLiveVisitRecovery']) {
      if (list.some(f => f.name.endsWith('/' + name))) targets.push(name);
    }
  }
  const found = new Map();
  for (const fn of list) {
    const id = fn.name.split('/').pop();
    if (!targets.includes(id)) {
      const payment = fn.serviceConfig?.secretEnvironmentVariables?.some(v => /razorpay|rzp/i.test(v.key));
      check(!payment || local[project].includes(id), 'Review new payment function ' + id);
      continue;
    }
    check(fn.name === 'projects/' + project + '/locations/' + REGION + '/functions/' + id &&
      fn.environment === 'GEN_2' && fn.state === 'ACTIVE' && !fn.serviceConfig.vpcConnector,
    'Check function state, region or connector for ' + id);
    found.set(id, fn);
  }
  check(found.size === targets.length, 'Missing payment functions. Review the deployed inventory.');
  return found;
}

function networkState(project, config) {
  const nics = config.directVpcNetworkInterface ?? [];
  if (!nics.length && (!config.directVpcEgress || config.directVpcEgress === 'DIRECT_VPC_EGRESS_UNSPECIFIED')) return 'dynamic';
  const prefix = 'projects/' + project + '/';
  const match = (v, path) => v === NAME || v === prefix + path + NAME;
  check(nics.length === 1 && match(nics[0].network, 'global/networks/') &&
    match(nics[0].subnetwork, 'regions/' + REGION + '/subnetworks/') &&
    config.directVpcEgress === ALL, 'Unexpected Direct VPC configuration. Refusing to replace it.');
  return 'attached';
}

function plan(project) {
  check([STAGING, PRODUCTION].includes(project), 'Specify a TrustKeyper project');
  const base = 'https://www.googleapis.com/compute/v1/projects/' + project + '/';
  const region = 'regions/' + REGION + '/';
  const network = base + 'global/networks/' + NAME;
  const subnet = base + region + 'subnetworks/' + NAME;
  const address = base + region + 'addresses/' + NAME;
  const cidr = project === STAGING ? '10.142.0.0/23' : '10.144.0.0/23';
  const nat = { name: NAME, natIpAllocateOption: 'MANUAL_ONLY', natIps: [address],
    sourceSubnetworkIpRangesToNat: 'LIST_OF_SUBNETWORKS',
    subnetworks: [{ name: subnet, sourceIpRangesToNat: ['PRIMARY_IP_RANGE'] }] };
  return [
    ['global/networks', { name: NAME, autoCreateSubnetworks: false }],
    [region + 'subnetworks', { name: NAME, network, ipCidrRange: cidr, privateIpGoogleAccess: true }],
    [region + 'addresses', { name: NAME, addressType: 'EXTERNAL', networkTier: 'PREMIUM' }],
    [region + 'routers', { name: NAME, network, nats: [nat] }],
  ];
}

// Reject unexpected existing networks, extra NAT addresses and broader subnet scopes.
function compatible(actual, expected) {
  if (Array.isArray(expected)) return Array.isArray(actual) && actual.length === expected.length &&
    expected.every((v, i) => compatible(actual[i], v));
  if (expected && typeof expected === 'object') return actual && Object.entries(expected)
    .every(([k, v]) => compatible(actual[k], v));
  return actual === expected;
}

async function google(url, method = 'GET', body) {
  const token = process.env.CLOUDSDK_AUTH_ACCESS_TOKEN;
  check(token, 'Provide a short-lived Google Cloud token via the process environment');
  const result = await fetch(url, { method, redirect: 'error', signal: AbortSignal.timeout(45000),
    headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body) });
  if (method === 'GET' && result.status === 404) return null;
  const json = await result.json();
  check(result.ok, 'Google API ' + result.status + ' ' + (json.error?.status || '') + ' ' +
    (json.error?.errors?.[0]?.reason || ''));
  return json;
}

async function wait(read, op, compute = false) {
  for (let i = 0; i < 180; i++) {
    check(op && !op.error, 'Google operation failed ' + (op?.error?.errors?.[0]?.code || op?.error?.code || ''));
    if (compute ? op.status === 'DONE' : op.done) return op.response;
    await sleep(5000);
    op = await read();
  }
  throw new Error('Operation timed out. Inspect the deployment before retrying.');
}

// An IAM-only, single-task job. Plain IP probes never have merchant credentials.
// Pin the Linux amd64 Google Cloud CLI image. Only its Python runtime is used.
async function probe(project, ip, api, identity) {
  const name = 'tk-egress-check-' + require('node:crypto').randomUUID().slice(0, 12);
  const base = 'https://run.googleapis.com/v2/';
  const jobs = base + 'projects/' + project + '/locations/' + REGION + '/jobs';
  const url = jobs + '/' + name;
  let code = [
    'import sys, time, urllib.request, ssl',
    'ctx = ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt")',
    'for endpoint in ["https://checkip.amazonaws.com/", "https://api.ipify.org/"]:',
    '    for attempt in range(10):',
    '        try:',
    '            with urllib.request.urlopen(endpoint, timeout=7, context=ctx) as response:',
    '                observed = response.read(64).decode("ascii").strip()',
    '            break',
    '        except OSError as error:',
    '            print(endpoint, type(error).__name__, flush=True)',
    '            if attempt == 9: sys.exit(2)',
    '            time.sleep(5)',
    '    print(endpoint, "matches reserved address", observed == sys.argv[1], flush=True)',
    '    if observed != sys.argv[1]: sys.exit(3)',
  ].join('\n');
  if (identity) {
    code += '\n' + require('node:fs').readFileSync(require('node:path').join(__dirname, 'razorpay-live-read.py'), 'utf8');
  }
  const task = {
    vpcAccess: { networkInterfaces: [{ network: NAME, subnetwork: NAME }], egress: 'ALL_TRAFFIC' },
    containers: [{
      image: 'gcr.io/google.com/cloudsdktool/google-cloud-cli@sha256:8163fd26f2a825749c89933bcdaa6010fa92fdafc214348b820e51cb1a751d12',
      command: ['/bin/sh'], args: ['-ec',
        'for py in /usr/lib/google-cloud-sdk/platform/bundledpythonunix/bin/python3 /usr/bin/python3 /usr/local/bin/python3; do ' +
        'if [ -x "$py" ]; then exec "$py" -c "$1" "$2"; fi; done; echo "Python runtime missing"; exit 1',
        'probe', code, ip],
    }],
    timeout: '260s', maxRetries: 0,
  };
  if (identity) {
    task.serviceAccount = identity;
    task.containers[0].env = ['RAZORPAY_LIVE_KEY_ID', 'RAZORPAY_LIVE_KEY_SECRET'].map(secret => ({
      name: secret, valueSource: { secretKeyRef: { secret, version: '1' } },
    }));
  }
  const create = await api(jobs + '?jobId=' + name, 'POST', {
    template: { taskCount: 1, parallelism: 1, template: task },
  });
  await wait(() => api(base + create.name), create);
  const job = await api(url);
  check(job?.name && base + job.name === url && job.etag && job.uid, 'Check temporary probe identity');
  try {
    const execution = await api(url + ':run', 'POST', { etag: job.etag });
    const result = await wait(() => api(base + execution.name), execution);
    check(result?.succeededCount === 1 && !result.failedCount, identity ? 'Live checks incomplete' : 'Outbound address was not verified');
    return { project, ip, status: identity
      ? 'Both IP checks and Live GET orders and transfers succeeded. Payouts untested.'
      : 'Both outbound checks matched the reserved address' };
  } finally {
    const current = await api(url);
    check(current?.uid === job.uid && current.etag, 'Probe identity changed. Inspect job before cleanup.');
    const remove = await api(url + '?etag=' + encodeURIComponent(current.etag), 'DELETE');
    await wait(() => api(base + remove.name), remove);
  }
}

// This tool has no IAM write operation. Require an operator-provisioned,
// short-lived grant on each secret. Never grant access to a shared runtime.
async function checkReader(api, secretUrl, identity) {
  const policy = await api(secretUrl + ':getIamPolicy?options.requestedPolicyVersion=3');
  const matching = (policy?.bindings || []).filter(b =>
    b.members?.includes('serviceAccount:' + identity));
  const binding = matching[0];
  const until = /^request\.time < timestamp\("([\dT:.-]+Z)"\)$/.exec(binding?.condition?.expression || '');
  const remaining = until && Date.parse(until[1]) - Date.now();
  check(matching.length === 1 && binding.role === 'roles/secretmanager.secretAccessor' &&
    binding.members.length === 1 && remaining > 60000 && remaining <= 20 * 60000,
  'Require time-limited access to both dedicated secrets');
}

async function run(project, action = 'audit', confirm, expectedIP, id, api = google) {
  const steps = plan(project);
  check(['audit', 'provision', 'probe', 'attach', 'live-read'].includes(action), 'Invalid operation');
  if (action !== 'audit') check(confirm === '--apply=' + project, 'Explicit project confirmation required');
  if (action === 'live-read') check(project === PRODUCTION && isIPv4(expectedIP) &&
    /^tk-rzp-read-[0-9a-f]{12}@trustkeyper\.iam\.gserviceaccount\.com$/.test(id),
  'Require production, allowlisted IP and dedicated temporary reader identity');
  const path = 'projects/' + project + '/';
  const functions = 'https://cloudfunctions.googleapis.com/v2/';
  const compute = 'https://compute.googleapis.com/compute/v1/' + path;
  const usage = 'https://serviceusage.googleapis.com/v1/';
  const service = usage + path + 'services/compute.googleapis.com';
  const list = await api(functions + path + 'locations/-/functions?pageSize=500');
  check(!list.nextPageToken && !list.unreachable?.length, 'Incomplete function inventory');
  const selected = inventory(project, list.functions);
  const dynamic = [...selected].filter(([, f]) => networkState(project, f.serviceConfig) === 'dynamic').map(([n]) => n);
  const summary = { project, region: REGION, functions: selected.size, dynamic };
  if ((await api(service)).state !== 'ENABLED') {
    if (action === 'audit') return { ...summary, status: 'Compute Engine disabled' };
    check(action === 'provision', 'Provision first');
    const op = await api(service + ':enable', 'POST', {});
    await wait(() => api(usage + op.name), op);
    check((await api(service)).state === 'ENABLED', 'Compute API still starting');
  }
  const resources = [];
  for (const [collection, spec] of steps) {
    const url = compute + collection;
    let actual = await api(url + '/' + NAME);
    if (!actual && action === 'provision') {
      const op = await api(url, 'POST', spec);
      const scope = collection.slice(0, collection.lastIndexOf('/'));
      await wait(() => api(compute + scope + '/operations/' + op.name), op, true);
      actual = await api(url + '/' + NAME);
    }
    if (!actual && action === 'audit') return { ...summary, status: 'Missing ' + collection };
    check(compatible(actual, spec), 'Missing or different resource in ' + collection);
    resources.push(actual);
  }
  const router = resources[3];
  let address = resources[2];
  // The router operation may complete before the address reflects its attachment.
  for (let i = 0; action === 'provision' && address.status === 'RESERVED' && i < 12; i++) {
    await sleep(5000);
    address = await api(compute + steps[2][0] + '/' + NAME);
    check(compatible(address, steps[2][1]), 'Unexpected address during NAT propagation');
  }
  const nat = router.nats[0];
  check(!nat.rules?.length && !nat.drainNatIps?.length && isIPv4(address.address) &&
    address.status === 'IN_USE', 'Check NAT allocation before proceeding');
  const ip = address.address;
  if (action === 'live-read') {
    check(expectedIP === ip && !dynamic.length, 'Check IP and serving function networking');
    check(!list.functions.some(fn => fn.serviceConfig?.serviceAccountEmail === id),
      'Never reuse an application identity');
    for (const secret of ['RAZORPAY_LIVE_KEY_ID', 'RAZORPAY_LIVE_KEY_SECRET']) {
      const secretUrl = 'https://secretmanager.googleapis.com/v1/' + path + 'secrets/' + secret;
      await checkReader(api, secretUrl, id);
      const version = await api(secretUrl + '/versions/latest');
      // Secret Manager may return a numeric project in the canonical resource name.
      const canonical = new RegExp('^projects/(trustkeyper|[0-9]+)/secrets/' + secret + '/versions/1$');
      check(version?.state === 'ENABLED' && canonical.test(version.name),
        'Review changed Live credential metadata');
    }
    return probe(project, ip, api, id);
  }
  if (action === 'probe') return probe(project, ip, api);
  if (action !== 'attach') return { ...summary, ip, status: 'Network configured. Verify actual outbound IP separately.' };
  check(expectedIP === ip && selected.has(id), 'Require verified IP and a reviewed function name');
  const fn = selected.get(id);
  if (!dynamic.includes(id)) return { project, id, status: 'Already attached' };
  const url = functions + fn.name;
  const fresh = await api(url);
  check(fresh.updateTime === fn.updateTime && fresh.state === 'ACTIVE' &&
    networkState(project, fresh.serviceConfig) === 'dynamic', 'Function changed. Audit again.');
  const serviceConfig = { directVpcNetworkInterface: [{ network: NAME, subnetwork: NAME }], directVpcEgress: ALL };
  const op = await api(url + '?updateMask=' + MASK, 'PATCH', { name: fn.name, serviceConfig });
  await wait(() => api(functions + op.name), op);
  const updated = await api(url);
  check(updated.state === 'ACTIVE' && networkState(project, updated.serviceConfig) === 'attached' &&
    updated.buildConfig.runtime === fn.buildConfig.runtime && updated.serviceConfig.uri === fn.serviceConfig.uri,
  'Verify function after update');
  return { project, id, ip, status: 'Attached' };
}

module.exports = { plan, run, calls, networkState };
if (require.main === module) {
  run(...process.argv.slice(2, 7)).then(console.log).catch(e => { console.error(e.message); process.exitCode = 1; });
}
