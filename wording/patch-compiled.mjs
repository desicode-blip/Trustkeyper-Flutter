// Usage: node patch-compiled.mjs in.js out.js report.txt   (needs `npm i acorn` beside it)
// Changes only the displayed word "broker" inside string literals of a compiled file,
// then proves that every other token is identical.
import fs from 'node:fs';
import * as acorn from 'acorn';
const [src, out, rep] = process.argv.slice(2);
const KEEP = new Set(['broker', 'brokers', 'Another broker', 'Another property broker']); // codes and saved values
const RX = /(?<![\w/$.#@;+,-])(property )?(brokers?|Brokers?)(?![\w/@-])(?!\.[a-z])(?!,\S)/g; // ",x" and ";x" are record field names
function words(s) {
  let first = s.trim().split(/\s+/).length > 4;
  let o = s.replace(RX, (m, prop, w) => {
    const full = prop || first; first = false;
    let t = (full ? 'property agent' : 'agent') + (/s$/.test(w) ? 's' : '');
    if (!prop && /^B/.test(w)) t = t[0].toUpperCase() + t.slice(1);
    return (full ? '\x01' : '\x02') + t;
  });
  o = o.replace(/\b([Aa]) \x02/g, '$1n ');
  return o.replace(/[\x01\x02]/g, '');
}
const tokens = s => [...acorn.tokenizer(s, { ecmaVersion: 'latest' })];
const code = fs.readFileSync(src, 'utf8'), toks = tokens(code);
let res = '', at = 0; const log = [];
for (const t of toks) {
  if (t.type.label !== 'string' || !/broker/i.test(t.value) || KEEP.has(t.value)) continue;
  const raw = code.slice(t.start, t.end), neu = words(raw.slice(1, -1));
  if (neu === raw.slice(1, -1)) continue;
  res += code.slice(at, t.start) + raw[0] + neu + raw[0]; at = t.end;
  log.push(raw + '\n  -> ' + neu);
}
res += code.slice(at);
const after = tokens(res);
if (after.length !== toks.length) throw Error('token count changed');
let changed = 0;
for (let i = 0; i < toks.length; i++) {
  const a = toks[i], b = after[i];
  if (a.type !== b.type) throw Error('token type changed');
  const x = code.slice(a.start, a.end), y = res.slice(b.start, b.end);
  if (x !== y) { if (a.type.label !== 'string' || !/broker/i.test(x) || /broker/i.test(y.replace(/brokerage/gi, '')) && !/[\w/]broker|broker[\w/]/i.test(y)) throw Error('unexpected change: ' + x); changed++; }
}
if (changed !== log.length) throw Error('count mismatch');
fs.writeFileSync(out, res); fs.writeFileSync(rep, log.join('\n') + '\n');
console.log(`${changed} texts changed, ${toks.length} tokens checked, everything else identical`);
