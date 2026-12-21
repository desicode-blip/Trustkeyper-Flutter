const path = require('node:path');
const { spawnSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
if (!/^demo-/.test(process.env.GCLOUD_PROJECT ?? '') ||
    !/^127\.0\.0\.1:\d+$/.test(process.env.FIRESTORE_EMULATOR_HOST ?? '')) {
  throw new Error('Finance acceptance requires explicitly isolated local emulators.');
}
const rules = spawnSync(process.execPath, ['--test', 'rules-test/finance.test.mjs'], {
  cwd: path.join(root, 'tests/backend_reference'), stdio: 'inherit', windowsHide: true,
});
if (rules.status !== 0) process.exit(rules.status ?? 1);
const python = path.join(root, 'functions/venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const result = spawnSync(python, ['-m', 'pytest', '-q', 'tests/backend/emulator/test_finance_native.py'], {
  cwd: root, stdio: 'inherit', windowsHide: true,
});
process.exitCode = result.status ?? 1;
