// Run only from a trusted operator machine. Never pass credentials in argv.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
const PROJECT = 'trustkeyper';
const BASE = 'https://secretmanager.googleapis.com/v1/projects/' + PROJECT + '/secrets';
const NAMES = ['RAZORPAY_LIVE_KEY_ID', 'RAZORPAY_LIVE_KEY_SECRET'];
const LABEL = 'trustkeyper-production';
const ROOT = fs.realpathSync(path.join(__dirname, '..'));

function ensure(ok) {
  if (!ok) throw new Error('Merchant validation failed.');
}

function parseExport(text) {
  const fields = {};
  for (const raw of text.replace(/^\uFEFF/, '').split(/\r?\n/)) {
    if (!raw.trim() || raw.trim().startsWith('#')) continue;
    const match = raw.trim().match(/^(?:RAZORPAY_|RZP_)?(KEY_ID|KEY_SECRET)\s*=\s*(["']?)([^\s"']+)\2$/);
    ensure(match && !Object.hasOwn(fields, match[1]));
    fields[match[1]] = match[3];
  }
  return [fields.KEY_ID, fields.KEY_SECRET];
}

function loadPrivateExport(location) {
  ensure(typeof location === 'string' && path.isAbsolute(location));
  const target = fs.realpathSync(location);
  const rel = path.relative(ROOT, target);
  ensure(rel.startsWith('..' + path.sep) || path.isAbsolute(rel));
  const stat = fs.statSync(target);
  ensure(stat.isFile() && stat.size <= 4096 && !fs.lstatSync(location).isSymbolicLink());
  return parseExport(fs.readFileSync(target, 'utf8'));
}

function verifyPair(pair, pin) {
  const [id, secret] = pair;
  ensure(typeof id === 'string' && /^rzp_live_[a-zA-Z0-9]{8,64}$/.test(id));
  ensure(typeof secret === 'string' && /^[!-~]{20,256}$/.test(secret));
  ensure(crypto.createHash('sha256').update(id).digest('hex') === pin);
}

async function token() {
  const auth = require('firebase-tools/lib/auth.js');
  const account = auth.getAllAccounts().find(a => a.user.email === 'ajay@trustkeyper.com');
  ensure(account);
  const result = await auth.getAccessToken(account.tokens.refresh_token, account.scopes ||
    account.tokens.scopes || ['https://www.googleapis.com/auth/cloud-platform']);
  ensure(result.access_token);
  return result.access_token;
}

function reviewRecipients(pair, env) {
  const python = path.join(ROOT, 'functions', 'venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  const script = path.join(ROOT, 'scripts', 'review-live-route.py');
  const childEnv = {
    TRUSTKEYPER_ROUTE_REVIEW_FILE: env.TRUSTKEYPER_ROUTE_REVIEW_FILE,
    TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256: env.TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256,
  };
  for (const name of ['SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'LANG']) {
    if (process.env[name]) childEnv[name] = process.env[name];
  }
  // The trusted child returns only the existing allowlisted, read-only review.
  // No credential file, shell arguments, inherited secrets or stderr forwarding.
  const child = spawnSync(python, ['-I', script, '--project=trustkeyper', '--read-only', '--private-pipe'], {
    cwd: ROOT, encoding: 'utf8', windowsHide: true, shell: false, timeout: 180000,
    env: childEnv, input: JSON.stringify(pair), maxBuffer: 128 * 1024,
  });
  ensure([0, 1].includes(child.status));
  const report = JSON.parse(child.stdout);
  ensure(report.readOnly === true && report.mode === 'live' && report.payoutAuthorized === false);
  return {...report, reviewComplete: child.status === 0};
}

async function execute(args, env, {
  getToken = token, request = fetch, read = loadPrivateExport, review = reviewRecipients,
} = {}) {
  const [project, action] = args;
  ensure(args.length === 2 && project === '--project=' + PROJECT &&
    ['--verify-stored', '--check-export', '--create-only', '--review-recipients'].includes(action));
  ensure(['GCLOUD_PROJECT', 'GOOGLE_CLOUD_PROJECT'].every(k => !env[k] || env[k] === PROJECT));
  ensure(!Object.keys(env).some(k => env[k] && (k.endsWith('_EMULATOR_HOST') || k === 'FUNCTIONS_EMULATOR')));
  const pin = env.TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256;
  ensure(typeof pin === 'string' && /^[a-f0-9]{64}$/.test(pin));
  let bearer;
  async function cloud(suffix, body, allowMissing = false) {
    bearer ??= await getToken();
    const result = await request(BASE + suffix, {
      method: body ? 'POST' : 'GET', redirect: 'error', signal: AbortSignal.timeout(15000),
      headers: { Authorization: 'Bearer ' + bearer, 'Content-Type': 'application/json' },
      ...(body && { body: JSON.stringify(body) }),
    });
    if (allowMissing && result.status === 404 && !result.ok) return null;
    ensure(result.ok);
    return result.json();
  }
  async function stored(name) {
    const version = await cloud('/' + name + '/versions/latest:access');
    ensure(version.name.endsWith('/secrets/' + name + '/versions/1'));
    return Buffer.from(version.payload.data, 'base64').toString('utf8');
  }
  if (action === '--review-recipients') {
    const source = env.TRUSTKEYPER_ROUTE_REVIEW_FILE;
    ensure(typeof source === 'string' && path.isAbsolute(source));
    const relative = path.relative(ROOT, fs.realpathSync(source));
    ensure(relative.startsWith('..' + path.sep) || path.isAbsolute(relative));
    ensure(fs.statSync(source).isFile() && fs.statSync(source).size <= 128 * 1024);
  }
  const pair = ['--verify-stored', '--review-recipients'].includes(action) ?
    [await stored(NAMES[0]), await stored(NAMES[1])] : read(env.TRUSTKEYPER_LIVE_EXPORT_FILE);
  verifyPair(pair, pin);
  if (action === '--review-recipients') return review(pair, env);
  async function lookup(resource) {
    const res = await request('https://api.razorpay.com/v1/' + resource + '?count=1&skip=0', {
      method: 'GET', redirect: 'error', signal: AbortSignal.timeout(15000),
      headers: { Authorization: 'Basic ' + Buffer.from(pair.join(':')).toString('base64') },
    });
    if (res.status === 403) return 'denied';
    ensure(res.ok);
    const value = await res.json();
    ensure(value.entity === 'collection' && Array.isArray(value.items) && value.items.length <= 1);
    return 'readable';
  }
  const orderAccess = await lookup('orders');
  ensure(orderAccess === 'readable');
  const transferAccess = await lookup('transfers');
  if (action === '--create-only') {
    // Resume an interrupted first import only for matching, labelled resources.
    const pending = [];
    for (const [index, name] of NAMES.entries()) {
      const info = await cloud('/' + name, undefined, true);
      if (info === null) {
        pending.push({name, index, create: true});
        continue;
      }
      ensure(info.labels?.integration === LABEL);
      const versions = await cloud('/' + name + '/versions');
      ensure(!versions.nextPageToken);
      if (!versions.versions?.length) pending.push({name, index, create: false});
      else ensure(versions.versions.length === 1 && versions.versions[0].state === 'ENABLED' &&
                  (await stored(name)) === pair[index]);
    }
    for (const {name, index, create} of pending) {
      if (create) await cloud('?secretId=' + name, {replication: {automatic: {}}, labels: {integration: LABEL}});
      const versions = await cloud('/' + name + '/versions');
      ensure(!versions.versions?.length && !versions.nextPageToken);
      const version = await cloud('/' + name + ':addVersion',
        {payload: {data: Buffer.from(pair[index]).toString('base64')}});
      ensure(version.name.endsWith('/secrets/' + name + '/versions/1'));
      ensure((await stored(name)) === pair[index]);
    }
  }
  return {project: PROJECT, mode: 'live', orderAccess, transferAccess,
    storageVerified: action !== '--check-export', checkoutEnabledByTool: false, payoutAuthorized: false};
}

module.exports = {parseExport, execute};
if (require.main === module) {
  execute(process.argv.slice(2), process.env).then(result => {
    console.log(JSON.stringify(result));
    if (result.reviewComplete === false || result.transferAccess === 'denied') process.exitCode = 1;
  }).catch(() => {
    console.error('Live setup incomplete. Check the project, private export, approved key fingerprint and access. Inspect existing versions before retrying.');
    process.exitCode = 2;
  });
}
