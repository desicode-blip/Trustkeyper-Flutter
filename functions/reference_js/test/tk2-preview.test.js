import { test } from 'node:test';
import assert from 'node:assert/strict';
import { tk2PreviewId, tk2PreviewPage, tk2PreviewTags } from '../tk2.js';

const listing = {
  id: 'pabc123', t: 'Prestige High Fields', a: 'Nanakramguda, Hyderabad', r: '2 BHK',
  rent: 56870, mi: 1, m: 0, f: 'Unfurnished', active: true,
  ph: ['/local/file.jpg', 'https://firebasestorage.googleapis.com/v0/b/x/o/a.jpg?alt=media&token=t'],
};

test('preview id: short property paths only', () => {
  assert.equal(tk2PreviewId('/p/pabc123'), 'pabc123');
  assert.equal(tk2PreviewId('/p/pabc123/4jc8lii'), 'pabc123');
  assert.equal(tk2PreviewId('/p/../x'), null);
  assert.equal(tk2PreviewId('/'), null);
});

test('preview tags: title, rent line and first uploaded photo; nothing private', () => {
  const tags = tk2PreviewTags({ ...listing, door: 'Flat 9', ownerName: 'X' }, 'https://site/p/pabc123');
  assert.match(tags, /og:title" content="2 BHK for ₹56,870 in Prestige High Fields"/);
  assert.doesNotMatch(tags, /og:description/);
  assert.match(tags, /og:image" content="https:\/\/firebasestorage.googleapis.com\/v0\/b\/x\/o\/a.jpg\?alt=media&amp;token=t"/);
  assert.doesNotMatch(tags, /Flat 9|ownerName/);
});

test('preview tags: off-market or missing house shows the plain TrustKeyper card', () => {
  for (const l of [null, { ...listing, active: false }]) {
    const tags = tk2PreviewTags(l, 'https://site/p/x');
    assert.match(tags, /og:title" content="TrustKeyper"/);
    assert.doesNotMatch(tags, /og:image/);
  }
});

test('preview page: tags at the top of head, old og tags dropped, text escaped', () => {
  const page = tk2PreviewPage('<html><head><meta name="description" content="TrustKeyper Flutter application"><meta property="og:title" content="old"><base href="/"></head></html>', tk2PreviewTags({ ...listing, t: '<b>"x"</b>' }, 'u'));
  assert.doesNotMatch(page, /content="old"|Flutter application/);
  assert.match(page, /in &lt;b&gt;&quot;x&quot;&lt;\/b&gt;/);
  assert.match(page, /<base href="\/">/);
});
