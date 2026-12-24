'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {execute, parseExport} = require('../live-merchant.cjs');
const pair = ['rzp_' + 'live_' + 'OfflineExample', 'x'.repeat(24)];
const args = ['--project=trustkeyper', '--create-only'];
const env = {TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256: crypto.createHash('sha256').update(pair[0]).digest('hex')};
const id = 'RAZORPAY_LIVE_KEY_ID';
const secret = 'RAZORPAY_LIVE_KEY_SECRET';
const base = 'https://secretmanager.googleapis.com/v1/projects/trustkeyper/secrets';

function setup({denied = '', fail = '', existing = {}} = {}) {
  const data = new Map(Object.entries(existing));
  const calls = [];
  const ok = body => ({ok:true, status:200, json:async()=>body});
  async function request(url, options) {
    calls.push([url, options.method]);
    assert.equal(options.redirect, 'error');
    if (url.startsWith('https://api.razorpay.com/v1/')) {
      assert.match(url, /^https:\/\/api\.razorpay\.com\/v1\/(orders|transfers)\?count=1&skip=0$/);
      assert.equal(options.method, 'GET');
      assert.equal(options.body, undefined);
      if (denied && url.includes(denied)) return {ok:false, status:403};
      return ok({entity:'collection', items:[{private:'redacted'}]});
    }
    assert.ok(url.startsWith(base));
    const body = options.body && JSON.parse(options.body);
    const suffix = url.slice(base.length);
    if (suffix.startsWith('?secretId=')) {
      const name = suffix.split('=')[1];
      assert.ok([id, secret].includes(name) && !data.has(name));
      data.set(name, {labels:body.labels});
      return ok({});
    }
    const name = suffix.split(/[/:]/)[1];
    assert.ok([id, secret].includes(name));
    if (!data.has(name)) return {status:404, ok:false};
    const entry = data.get(name);
    if (suffix === '/' + name) return ok({labels:entry.labels});
    if (suffix.endsWith('/versions')) return ok({versions:entry.value ? [{state:'ENABLED'}] : []});
    const version = 'projects/1/secrets/' + name + '/versions/1';
    if (suffix.endsWith(':addVersion')) {
      assert.ok(!entry.value);
      if (fail === name) throw Error('private');
      entry.value = Buffer.from(body.payload.data,'base64').toString();
      return ok({name:version});
    }
    assert.equal(suffix, '/' + name + '/versions/latest:access');
    return ok({name:version, payload:{data:Buffer.from(entry.value).toString('base64')}});
  }
  return {data, calls, request, read:()=>pair, getToken:async()=>'offline'};
}

test('export requires exactly one pair, rejects shell directives and duplicate values', () => {
  const text = '# local\r\nRAZORPAY_KEY_ID=' + pair[0] + '\r\nRAZORPAY_KEY_SECRET="' + pair[1] + '"';
  assert.deepEqual(parseExport(text), pair);
  for (const line of ['KEY_ID=new','export KEY_ID=other','UNKNOWN=thing']) {
    assert.throws(()=>parseExport(text+'\n'+line));
  }
});

test('wrong target, simulator, incorrect merchant and Test credentials fail before network', async()=>{
  const ctx = setup();
  for (const [a,e] of [[[],env],[['--project=trustkeyper-app-staging',args[1]],env],
    [args,{...env,FIRESTORE_EMULATOR_HOST:'host'}],[args,{...env,GCLOUD_PROJECT:'other'}],
    [args,{TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256:'b'.repeat(64)}]]) {
    await assert.rejects(execute(a,e,ctx));
  }
  ctx.read = ()=>[pair[0].replace('live','test'),pair[1]];
  await assert.rejects(execute(args,env,ctx));
  assert.deepEqual(ctx.calls, []);
});

test('a private export can be checked with only two reads and no cloud credentials', async()=>{
  const ctx = setup({denied:'transfers'});
  ctx.getToken = ()=>assert.fail('unexpected cloud access');
  const result = await execute([args[0],'--check-export'],env,ctx);
  assert.equal(result.storageVerified, false);
  assert.equal(result.transferAccess,'denied');
  assert.equal(ctx.calls.length,2);
  assert.equal(result.payoutAuthorized,false);
});

test('invalid merchant access never writes',async()=>{
  const ctx = setup({denied:'orders'});
  await assert.rejects(execute(args,env,ctx));
  assert.equal(ctx.data.size,0);
});

test('new secrets are independently read back, subsequent runs issue no writes',async()=>{
  const ctx = setup();
  const result = await execute(args,env,ctx);
  assert.equal(result.storageVerified,true);
  assert.equal(result.transferAccess,'readable');
  assert.equal(ctx.data.size,2);
  assert.equal(ctx.data.get(secret).value,pair[1]);
  assert.equal(ctx.data.get(id).value,pair[0]);
  assert.equal(ctx.calls.filter(([,m])=>m==='POST').length,4);
  for(const value of [...pair,'private','redacted']) assert.ok(!JSON.stringify(result).includes(value));
  ctx.calls.length = 0;
  await execute(args,env,ctx);
  ctx.read = ()=>assert.fail('unexpected private file read');
  await execute([args[0],'--verify-stored'],env,ctx);
  assert.ok(ctx.calls.every(([,m])=>m==='GET'));
});

test('a failed first import can resume without replacing the saved value',async()=>{
  const ctx = setup({fail:secret});
  await assert.rejects(execute(args,env,ctx));
  const resumed = setup({existing:Object.fromEntries(ctx.data)});
  await execute(args,env,resumed);
  assert.equal(resumed.calls.filter(([,m])=>m==='POST').length,1);
});

test('stored recipient review requires a private file before any secret reads',async()=>{
  const ctx = setup();
  const reviewArgs = [args[0], '--review-recipients'];
  await assert.rejects(execute(reviewArgs,env,ctx));
  await assert.rejects(execute(reviewArgs,{...env,TRUSTKEYPER_ROUTE_REVIEW_FILE:__filename},ctx));
  assert.deepEqual(ctx.calls,[]);
});

test('recipient review passes a pinned pair privately without reading a key file or writing',async t=>{
  const fs = require('node:fs');
  const path = require('node:path');
  const folder = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'tk-live-check-'));
  const file = path.join(folder, 'offline.json');
  fs.writeFileSync(file, '{}');
  t.after(()=>{ fs.unlinkSync(file); fs.rmdirSync(folder); });
  const ctx = setup({existing:{[id]:{value:pair[0]},[secret]:{value:pair[1]}}});
  ctx.read = ()=>assert.fail('unexpected export access');
  ctx.review = (loaded,settings)=>{
    assert.deepEqual(loaded,pair);
    assert.equal(settings.TRUSTKEYPER_ROUTE_REVIEW_FILE,file);
    return {reviewComplete:false, payoutAuthorized:false};
  };
  const result = await execute([args[0],'--review-recipients'],{...env,TRUSTKEYPER_ROUTE_REVIEW_FILE:file},ctx);
  assert.equal(result.payoutAuthorized,false);
  assert.deepEqual(ctx.calls.map(([,method])=>method),['GET','GET']);
  assert.ok(ctx.calls.every(([url])=>url.startsWith(base)));
});

test('a conflicting shared key blocks both writes',async()=>{
  for (const item of [{value:'different'}, {labels:{integration:'trustkeyper-production'}, value:'different'}]) {
    const ctx = setup({existing:{[secret]:item}});
    await assert.rejects(execute(args,env,ctx));
    assert.ok(ctx.calls.every(([,m])=>m==='GET'));
  }
});
