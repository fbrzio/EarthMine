// Installs the npm packages outside the repo and links them back as frontend/node_modules.
//
// Why: the repo sits inside OneDrive, and node_modules must not be synced. A plain "npm install"
// here replaces the link with a real folder, so always install through this script:
//
//     node scripts/install-deps.mjs          (same as: npm run deps)
//
// Where the packages go, first match wins:
//   1. EARTHMINE_FRONTEND_DEPS                      (a folder of your choice)
//   2. <EARTHMINE_DATA_DIR>/frontend_deps           (environment variable, or the repo's .env file)
//   3. no data folder set: a normal "npm install" in this folder.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const frontend = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const link = path.join(frontend, 'node_modules');
const npmArgs = process.argv.slice(2).length ? process.argv.slice(2) : ['install', '--no-audit', '--no-fund'];

function dataDirFromDotenv() {
  const file = path.join(frontend, '..', '.env');
  if (!fs.existsSync(file)) return undefined;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = /^\s*EARTHMINE_DATA_DIR\s*=\s*(.+?)\s*$/.exec(line);
    if (m) return m[1].replace(/^['"]|['"]$/g, '');
  }
  return undefined;
}

function depsDir() {
  if (process.env.EARTHMINE_FRONTEND_DEPS) return path.resolve(process.env.EARTHMINE_FRONTEND_DEPS);
  const data = process.env.EARTHMINE_DATA_DIR || dataDirFromDotenv();
  return data ? path.resolve(data, 'frontend_deps') : null;
}

function npm(cwd) {
  // One command string: npm is a .cmd file on Windows, so it has to go through the shell.
  const r = spawnSync(['npm', ...npmArgs].join(' '), { cwd, stdio: 'inherit', shell: true });
  if (r.status !== 0) process.exit(r.status ?? 1);
}

function isLink(p) {
  try {
    return fs.lstatSync(p).isSymbolicLink();
  } catch {
    return false;
  }
}

/** Removes the link itself, never the folder it points to. */
function removeLink(p) {
  try {
    fs.rmdirSync(p); // Windows junction
  } catch {
    fs.unlinkSync(p); // symbolic link elsewhere
  }
}

const deps = depsDir();
if (!deps) {
  console.log('No EARTHMINE_DATA_DIR set: installing into frontend/node_modules as usual.');
  npm(frontend);
  process.exit(0);
}

const target = path.join(deps, 'node_modules');
fs.mkdirSync(target, { recursive: true });
for (const name of ['package.json', 'package-lock.json']) {
  const src = path.join(frontend, name);
  if (fs.existsSync(src)) fs.copyFileSync(src, path.join(deps, name));
}
console.log(`Installing packages into ${target}`);
npm(deps);

// Keep the lock file with the code.
const lock = path.join(deps, 'package-lock.json');
if (fs.existsSync(lock)) fs.copyFileSync(lock, path.join(frontend, 'package-lock.json'));

if (isLink(link)) {
  if (fs.realpathSync(link) !== fs.realpathSync(target)) {
    removeLink(link);
    fs.symlinkSync(target, link, 'junction');
  }
} else if (fs.existsSync(link)) {
  console.error(
    `\n${link} is a real folder, not a link.\nDelete that folder, then run this script again.`,
  );
  process.exit(1);
} else {
  fs.symlinkSync(target, link, 'junction');
}
console.log(`Linked ${link} -> ${target}`);
