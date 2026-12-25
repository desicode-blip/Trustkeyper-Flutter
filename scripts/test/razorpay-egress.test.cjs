const test = require('node:test');
const assert = require('node:assert/strict');
const { run, plan, calls, networkState } = require('../razorpay-egress.cjs');
const stage = 'trustkeyper-app-staging';
const prod = 'trustkeyper';
const address = '192.0.2.7';
function fixture(project, enabled = true) {
  const steps = plan(project);
  const resources = new Map(steps.map(([collection, item]) => [collection,
    collection.endsWith('/addresses') ? { ...item, status: 'IN_USE', address } : item]));
  const functions = calls[project].map(id => ({
    name: 'projects/' + project + '/locations/asia-south1/functions/' + id,
    state: 'ACTIVE', environment: 'GEN_2', buildConfig: { runtime: 'synthetic' },
    serviceConfig: { uri: 'https://example.test/' + id, secretEnvironmentVariables: [{ key: 'RAZORPAY_TEST' }] },
  }));
  const writes = [];
  async function api(url, method = 'GET', body) {
    assert.ok(url.includes('/projects/' + project + '/'));
    if (method !== 'GET') writes.push({ url, method, body });
    if (url.endsWith(':enable')) { enabled = true; return { done: true }; }
    if (url.endsWith('services/compute.googleapis.com')) return { state: enabled ? 'ENABLED' : 'DISABLED' };
    if (url.includes('/functions?pageSize=')) return { functions };
    for (const [path] of steps) {
      if (url.endsWith('/' + path + '/tk-razorpay-egress')) return resources.get(path);
      if (url.endsWith('/' + path) && method === 'POST') {
        resources.set(path, path.endsWith('/addresses') ? { ...body, status: 'IN_USE', address } : body);
        return { status: 'DONE' };
      }
    }
    const fn = functions.find(f => url.includes('/' + f.name));
    assert.ok(fn);
    if (method === 'GET') return structuredClone(fn);
    assert.equal(method, 'PATCH');
    Object.assign(fn.serviceConfig, body.serviceConfig);
    return { done: true };
  }
  return { api, writes, functions, resources };
}
test('audit has no writes even if Compute Engine is disabled', async () => {
  for (const project of [stage, prod]) {
    const { api, writes } = fixture(project, false);
    const result = await run(project, 'audit', null, null, null, api);
    assert.match(result.status, /disabled/);
    assert.equal(result.dynamic.length, calls[project].length);
    assert.deepEqual(writes, []);
  }
});
test('only approved target names and exact confirmations permit changes', async () => {
  assert.throws(() => plan('another-project'));
  const { api, writes } = fixture(prod, false);
  await assert.rejects(run(prod, 'provision', '--apply=' + stage, null, null, api), /confirmation/);
  await assert.rejects(run(prod, 'attach', '--apply=' + prod, address, 'beginRentPayment', api), /Provision first/);
  assert.deepEqual(writes, []);
});
test('provision is repeatable with a single manual regional IP on a dedicated subnet', async () => {
  const { api, resources, writes } = fixture(stage, false);
  resources.clear();
  const provision = () => run(stage, 'provision', '--apply=' + stage, null, null, api);
  assert.equal((await provision()).ip, address);
  assert.equal((await provision()).ip, address);
  assert.equal(writes.length, 5);
  assert.equal(writes[3].body.ipVersion, undefined); // Regional reservations reject this option.
  const nat = writes.at(-1).body.nats[0];
  assert.equal(nat.natIpAllocateOption, 'MANUAL_ONLY');
  assert.equal(nat.natIps.length, 1);
  assert.equal(nat.sourceSubnetworkIpRangesToNat, 'LIST_OF_SUBNETWORKS');
  assert.ok(nat.natIps[0].includes('/' + stage + '/regions/asia-south1/'));
  assert.equal(writes[2].body.privateIpGoogleAccess, true);
});
test('unreviewed payment handlers, IP drift and unknown targets block attachment', async () => {
  const { api, resources, writes, functions } = fixture(stage);
  const attach = (ip, id) => run(stage, 'attach', '--apply=' + stage, ip, id, api);
  await assert.rejects(attach('192.0.2.8', 'beginRentPayment'), /verified IP/);
  await assert.rejects(attach(address, 'unrelated'), /reviewed function/);
  functions.push({ ...functions[0], name: 'newPaymentEndpoint' });
  await assert.rejects(attach(address, 'beginRentPayment'), /Review new/);
  functions.pop();
  resources.get('regions/asia-south1/routers').nats[0].natIps.push('another-address');
  await assert.rejects(attach(address, 'beginRentPayment'), /different resource/);
  assert.throws(() => networkState(stage, { directVpcNetworkInterface: [{network: 'unrelated'}] }));
  assert.deepEqual(writes, []);
});
test('changes only the two egress fields for one reviewed function and skips repeats', async () => {
  const { api, writes } = fixture(stage);
  const attach = () => run(stage, 'attach', '--apply=' + stage, address, 'tk2FinanceOnboard', api);
  await attach();
  await attach();
  assert.equal(writes.length, 1);
  assert.ok(writes[0].url.endsWith('/tk2FinanceOnboard?updateMask=serviceConfig.directVpcNetworkInterface,serviceConfig.directVpcEgress'));
  assert.deepEqual(Object.keys(writes[0].body), ['name', 'serviceConfig']);
  assert.deepEqual(writes[0].body.serviceConfig, {
    directVpcNetworkInterface: [{ network: 'tk-razorpay-egress', subnetwork: 'tk-razorpay-egress' }],
    directVpcEgress: 'VPC_EGRESS_ALL_TRAFFIC',
  });
});

test('private egress check requires a successful task and cleans up only the job it created', async () => {
  for (const success of [true, false]) {
    const { api } = fixture(stage);
    let job, removed = false;
    async function mock(url, method, body) {
      if (!url.startsWith('https://run.googleapis.com/')) return api(url, method, body);
      const id = new URL(url).searchParams.get('jobId');
      if (id) {
        job = { name: 'projects/' + stage + '/locations/asia-south1/jobs/' + id, uid: 'same', etag: 'version' };
        const task = body.template.template;
        assert.equal(task.vpcAccess.egress, 'ALL_TRAFFIC');
        assert.deepEqual(task.containers[0].command, ['/bin/sh']);
        assert.match(task.containers[0].args.at(-2), /ca-certificates\.crt/);
        assert.equal(task.containers[0].args.at(-1), address);
        assert.equal(task.containers[0].env, undefined);
        return { done: true };
      }
      if (url.endsWith(':run')) return { done: true, response: { succeededCount: Number(success) } };
      if (method === 'DELETE') {
        assert.ok(url.endsWith(job.name + '?etag=version'));
        removed = true;
        return { done: true };
      }
      return job;
    }
    const result = run(stage, 'probe', '--apply=' + stage, null, null, mock);
    if (success) assert.equal((await result).ip, address);
    else await assert.rejects(result, /not verified/);
    assert.ok(removed);
  }
});

test('Live checks pin network, runtime identity and credential versions before job creation', async () => {
  const identity = 'tk-rzp-read-012345abcdef@trustkeyper.iam.gserviceaccount.com';
  let duration = 15;
  const { api, functions, writes } = fixture(prod);
  let version = 1, job, task, deleted = false;
  async function mock(url, method, body) {
    if (url.startsWith('https://secretmanager.googleapis.com/')) {
      if (url.endsWith(':getIamPolicy?options.requestedPolicyVersion=3')) {
        assert.equal(method, undefined);
        const expiry = new Date(Date.now() + duration * 60000).toISOString();
        return { bindings: [{ role: 'roles/secretmanager.secretAccessor', members: ['serviceAccount:' + identity],
          condition: duration ? { expression: 'request.time < timestamp("' + expiry + '")' } : undefined }] };
      }
      assert.match(url, /\/secrets\/RAZORPAY_LIVE_KEY_(ID|SECRET)\/versions\/latest$/);
      assert.equal(method, undefined);
      return { state: 'ENABLED', name: new URL(url).pathname.slice(4).replace('latest', version) };
    }
    if (!url.startsWith('https://run.googleapis.com/')) return api(url, method, body);
    const id = new URL(url).searchParams.get('jobId');
    if (id) {
      job = { name: 'projects/trustkeyper/locations/asia-south1/jobs/' + id, uid: 'one', etag: 'version' };
      task = body.template.template;
      return { done: true };
    }
    if (url.endsWith(':run')) return { done: true, response: { succeededCount: 1 } };
    if (method === 'DELETE') {
      deleted = true;
      return { done: true };
    }
    return job;
  }
  const read = (project = prod, ip = address) => run(project, 'live-read', '--apply=' + project, ip, identity, mock);
  await assert.rejects(read(stage), /Require production/);
  await assert.rejects(read(), /networking/);
  for (const fn of functions) Object.assign(fn.serviceConfig, {
    directVpcNetworkInterface: [{ network: 'tk-razorpay-egress', subnetwork: 'tk-razorpay-egress' }],
    directVpcEgress: 'VPC_EGRESS_ALL_TRAFFIC',
  });
  await assert.rejects(run(prod, 'live-read', '--apply=' + prod, address,
    '123-compute@developer.gserviceaccount.com', mock), /identity/);
  functions[0].serviceConfig.serviceAccountEmail = identity;
  await assert.rejects(read(), /identity/);
  delete functions[0].serviceConfig.serviceAccountEmail;
  for (duration of [0, -1, 30]) await assert.rejects(read(), /time-limited/);
  duration = 15;
  await assert.rejects(read(prod, '192.0.2.10'), /networking/);
  version = 2;
  await assert.rejects(read(), /metadata/);
  assert.equal(task, undefined);
  version = 1;
  assert.match((await read()).status, /Payouts untested/);
  assert.equal(task.serviceAccount, identity);
  assert.equal(task.maxRetries, 0);
  const container = task.containers[0];
  assert.deepEqual(container.env, ['RAZORPAY_LIVE_KEY_ID', 'RAZORPAY_LIVE_KEY_SECRET'].map(secret => ({
    name: secret, valueSource: { secretKeyRef: { secret, version: '1' } },
  })));
  const code = container.args.at(-2);
  assert.ok(code.indexOf('sys.exit(3)') < code.indexOf('import base64'));
  assert.ok(deleted);
  assert.deepEqual(writes, []);
});
