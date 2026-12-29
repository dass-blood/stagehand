import cues from '../cues.json';
import replay from '../replay.json';

interface Raw {
  id: string;
  path: string;
  role: string;
  name: string;
  value?: string;
  checked?: boolean;
  disabled?: boolean;
  children?: Raw[];
}

export interface Node extends Omit<Raw, 'children'> {
  children: Node[];
  mark: 'same' | 'changed' | 'removed';
  target: boolean;
  /** Position in the client's candidate list. */
  candidate?: number;
}

export interface Cue {
  title: string;
  note: string;
  command: string;
  status: number;
  stdout: string;
  stderr: string;
  clock: number;
  recorded?: object;
  tree?: Node[];
}

export const version = replay.version;

const quote = (arg: string) => (/^[\w./-]+$/.test(arg) ? arg : `"${arg}"`);

/** What each flag of a selector means for a node. Enough for the commands in cues.json. */
const holds: Record<string, (node: Raw, want: string) => boolean> = {
  '--role': (node, want) => node.role === want,
  '--name': (node, want) => node.name === want,
  '--path': (node, want) => node.path === want,
  '--text': (node, want) => node.name === want || node.value === want,
};

function selects(args: string[], node: Raw): boolean {
  const flags = args.flatMap((arg, i) => (arg in holds ? [[arg, args[i + 1]] as const] : []));
  return args[0] !== 'launch' && flags.length > 0 && flags.every(([flag, want]) => holds[flag](node, want));
}

/** The nodes of `now`, with those that only `before` had put back in place and marked. */
function merge(before: Raw[] | undefined, now: Raw[], args: string[], candidates: string[]): Node[] {
  const list: { raw: Raw; removed: boolean }[] = now.map((raw) => ({ raw, removed: false }));
  before?.forEach((raw, i) => {
    if (now.some((node) => node.id === raw.id)) return;
    const previous = before[i - 1]?.id;
    list.splice(list.findIndex((item) => item.raw.id === previous) + 1, 0, { raw, removed: true });
  });
  return list.map(({ raw, removed }) => {
    const old = before?.find((node) => node.id === raw.id);
    const same = !old || (['name', 'value', 'checked', 'disabled'] as const).every((key) => old[key] === raw[key]);
    const children = raw.children ?? [];
    const at = candidates.indexOf(raw.id);
    return {
      ...raw,
      children: removed ? merge(children, [], args, candidates) : merge(old?.children, children, args, candidates),
      mark: removed ? 'removed' : same ? 'same' : 'changed',
      target: at < 0 && selects(args, raw),
      candidate: at < 0 ? undefined : at,
    };
  });
}

export const steps: Cue[] = cues.map(({ title, note, args }, i) => {
  const step = replay.steps[i] as (typeof replay.steps)[number] & { tree?: Raw[]; recorded?: object };
  if (step.args.join('\0') !== args.join('\0')) {
    throw new Error(`replay.json does not match cues.json at step ${i + 1}. Run npm run capture.`);
  }
  const { status, stdout, stderr, clock, recorded, tree } = step;
  const before = (replay.steps[i - 1] as { tree?: Raw[] } | undefined)?.tree;
  const candidates = [...stderr.matchAll(/^ {2}\[\d+\] .* #([0-9a-f]{16})$/gm)].map((match) => match[1]);
  return {
    title,
    note,
    command: ['stagehand', ...args.map(quote)].join(' '),
    status,
    stdout: stdout.trimEnd(),
    stderr: stderr.trimEnd(),
    clock,
    recorded,
    tree: tree && merge(before, tree, args, candidates),
  };
});
