const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

// This prepares a Python-only review bundle and never deploys it.
const functions = path.resolve(__dirname, '../functions');
const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'trustkeyper-tk2-python-'));
const source = path.join(directory, 'functions');
fs.mkdirSync(source);
fs.cpSync(path.join(functions, 'backend'), path.join(source, 'backend'), {
  recursive: true, filter: value => !value.includes('__pycache__'),
});
fs.copyFileSync(path.join(functions, 'requirements.txt'), path.join(source, 'requirements.txt'));
fs.copyFileSync(path.join(functions, 'constraints.txt'), path.join(source, 'constraints.txt'));
const environment = path.join(functions, 'venv');
if (fs.existsSync(environment)) {
  fs.symlinkSync(environment, path.join(source, 'venv'), process.platform === 'win32' ? 'junction' : 'dir');
}
fs.writeFileSync(path.join(source, 'main.py'),
  'from backend.infrastructure.firebase.app import initializeApp\n' +
  'from backend.api.tk2 import ENDPOINTS\nfrom backend.api.transport import bind_export\n' +
  'initializeApp()\nfor name, endpoint in ENDPOINTS.items():\n' +
  '    globals()[name] = bind_export(name, endpoint)\n');

const config = {
  functions: [{ source: 'functions', runtime: 'python314', codebase: 'authentication',
    ignore: ['venv', '__pycache__', '*.pyc', '*.log', '.env.local', '.secret.local'] }],
};
fs.writeFileSync(path.join(directory, 'firebase.json'), JSON.stringify(config, null, 2) + '\n');
console.log(directory);
