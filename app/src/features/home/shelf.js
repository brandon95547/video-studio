/** The orders the videos can be in. The server sends them last edited first. */
export const ORDERS = [
  ['edited', 'Last edited'],
  ['title', 'Title'],
  ['length', 'Longest first'],
];
const COMPARE = {
  edited: (a, b) => b.changed - a.changed,
  title: (a, b) => a.title.localeCompare(b.title, undefined, { numeric: true, sensitivity: 'base' }),
  length: (a, b) => b.seconds - a.seconds,
};

const plain = (text) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

/** The videos whose title has every word of the search, in the chosen order. */
export function found(projects, search, order) {
  const wanted = plain(search).split(/\s+/).filter(Boolean);
  return projects.filter((project) => wanted.every((word) => plain(project.title).includes(word))).sort(COMPARE[order]);
}

const STANDS = {
  new: { word: 'Not made yet' },
  draft: { word: 'Draft ready', kind: 'ok' },
  final: { word: 'Final ready', kind: 'ok' },
  changed: { word: 'Changed since' },
};

/** What a card says of its video: { word, kind }, or nothing until it is known. jobs: all of them, from useRenders. */
export function status(standing, jobs, name) {
  const own = jobs.filter((job) => job.project === name);
  const job = own.find(({ state }) => state === 'running' || state === 'waiting');
  if (job?.state === 'waiting') return { word: 'Waiting', kind: 'busy' };
  if (job) {
    const part = job.total ? ` ${Math.round((job.done / job.total) * 100)}%` : '';
    return { word: `Making the ${job.quality}${part}`, kind: 'busy' };
  }
  if (own.length > 0) return { word: `The ${own.at(-1).quality} failed`, kind: 'bad' };
  return STANDS[standing];
}
