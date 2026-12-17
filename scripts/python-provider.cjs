// Developer smoke tools use the same native Python provider as Firebase.
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const python = path.join(root, 'functions/venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');

function invoke(family, method, credentials, args) {
  const response = spawnSync(python, [path.join(__dirname, 'provider_rpc.py')], {
    input: JSON.stringify({ family, method, credentials, args }), encoding: 'utf8', windowsHide: true,
    maxBuffer: 2 * 1024 * 1024, timeout: 30000,
  });
  if (response.error) throw new Error('Python provider worker did not complete.');
  let value;
  try { value = JSON.parse(response.stdout); } catch { throw new Error('Python provider response was unavailable.'); }
  if (response.status !== 0 || value.error) {
    const error = new Error('Python Test provider operation failed.');
    error.code = value.error?.code ?? 'internal';
    throw error;
  }
  return value.result;
}

exports.provider = (family, credentials) => new Proxy({}, {
  get: (_, method) => async (...args) => invoke(family, method, credentials, args),
});
exports.validPaymentSignature = (payload, signature, credentials) =>
  invoke('signature', 'verify', credentials, [payload, signature, credentials.keySecret]);
