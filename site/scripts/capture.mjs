// Runs the commands in src/cues.json against the real checklist app and writes what happened to
// src/replay.json. Build the client and the example into build/ first: tests/run.sh does both.
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const site = new URL('..', import.meta.url).pathname;
const bin = join(site, '../build');
const cues = JSON.parse(readFileSync(join(site, 'src/cues.json'), 'utf8'));
const cwd = mkdtempSync(join(tmpdir(), 'stagehand-capture-'));
const env = { ...process.env, STAGEHAND_DIR: join(cwd, 'sessions') };
copyFileSync(join(bin, 'checklist'), join(cwd, 'checklist'));

const stagehand = (args) => {
  const { status, stdout, stderr } = spawnSync(join(bin, 'stagehand'), args, { cwd, env, encoding: 'utf8' });
  return { status, stdout, stderr };
};
const flat = (nodes) => nodes.flatMap((node) => [node, ...flat(node.children ?? [])]);

// The view keys in examples/checklist/checklist.blood. A state check that cannot hold makes the client
// report the id behind a path without touching the app.
const paths = ['root', 'root/title', 'root/summary', 'root/new', 'root/new/draft', 'root/new/add', 'root/items'];
for (const n of [1, 2, 3]) paths.push(...['', '/done', '/remove'].map((key) => `root/items/item-${n}${key}`));
paths.push('root/footer', ...['clear', 'quit', 'status'].map((key) => `root/footer/${key}`));

const byId = {};
let clock = 0;
let recorded = 0;
try {
  const steps = cues.map(({ args }) => {
    const step = { args, ...stagehand(args) };
    if (args[0] === 'launch') {
      for (const path of paths) {
        const reply = JSON.parse(stagehand(['expect', '--path', path, '--value', '\u0001', '--json']).stdout);
        byId[reply.error.candidates[0].id] = path;
      }
    }
    if (args[0] === 'advance') clock += Number(args[1]);
    const { ok, tree } = JSON.parse(stagehand(['tree', '--json']).stdout);
    if (ok) {
      for (const node of flat(tree)) node.path = byId[node.id];
      step.tree = tree;
    }
    step.clock = clock;
    const saved = existsSync(join(cwd, 'checklist.json'))
      ? JSON.parse(readFileSync(join(cwd, 'checklist.json'), 'utf8')).steps
      : [];
    if (saved.length > recorded) step.recorded = saved.at(-1);
    recorded = saved.length;
    return step;
  });
  const version = stagehand(['--version']).stdout.trim();
  writeFileSync(join(site, 'src/replay.json'), JSON.stringify({ version, steps }, null, 2) + '\n');
} finally {
  stagehand(['stop']);
  rmSync(cwd, { recursive: true });
}
