// Portable developer tooling. The deployed backend itself runs only Python.
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const backend = path.join(root, 'functions');
const python = path.join(backend, 'venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const action = process.argv[2] ?? 'test';

function run(program, args, cwd = root) {
  const result = spawnSync(program, args, { cwd, stdio: 'inherit', shell: false, windowsHide: true });
  if (result.error) throw new Error(`Could not start ${path.basename(program)}. Install Python 3.14 and run npm run setup:backend.`);
  if (result.status !== 0) process.exit(result.status ?? 1);
}

if (action === 'setup') {
  const bootstrap = process.env.TRUSTKEYPER_PYTHON || 'python';
  run(bootstrap, ['-c', 'import sys; assert sys.version_info[:2] == (3,14), "Python 3.14 is required"']);
  if (!fs.existsSync(python)) run(bootstrap, ['-m', 'venv', path.join(backend, 'venv')]);
  run(python, ['-m', 'pip', 'install', '-r', 'requirements-dev.txt'], backend);
} else {
  if (!fs.existsSync(python)) throw new Error('Run npm run setup:backend first.');
  const actions = {
    test: ['-m', 'pytest', '-q', 'tests/backend/test_ported', 'tests/backend/unit', 'tests/website'],
    'test-web': ['-m', 'pytest', '-q', 'tests/website'],
    'test-emulator': ['-m', 'pytest', '-q', 'tests/backend/emulator'],
    check: ['-m', 'compileall', '-q', 'functions/backend', 'functions/main.py', 'website/api/web_api'],
    inspect: ['scripts/describe-endpoint.py'],
  };
  if (!actions[action]) throw new Error(`Unknown backend action: ${action}`);
  run(python, actions[action].concat(process.argv.slice(3)), root);
}
