import { words } from '../../shared/names.js';

/** What one edit did to a storyboard, worked out from the storyboard before it and after it. */

const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
const keysOf = (a, b) => [...new Set([...Object.keys(a), ...Object.keys(b)])].filter((key) => !same(a[key], b[key]));

const VIDEO = { title: 'edit video title', format: 'change shape', style: 'change style', text: 'change lettering' };
const SHOT = {
  note: 'edit note',
  line: 'edit words',
  title: 'edit title',
  title_place: 'move title',
  scene: 'change scene',
  framing: 'change camera',
  move: 'change camera move',
  seconds: 'change length',
};
const MEMBER = {
  character: 'change character',
  action: 'change move',
  mood: 'change mood',
  position: 'move',
  to: 'move where they go',
  turn: 'turn',
};

function castChange(was, now, nameOf) {
  if (was.length !== now.length) {
    const [longer, shorter, what] = now.length > was.length ? [now, was, 'add'] : [was, now, 'take out'];
    const at = longer.findIndex((member, i) => member.character !== shorter[i]?.character);
    return { key: `cast-${now.length}`, label: `${what} ${nameOf(longer[at].character)}` };
  }
  const index = now.findIndex((member, i) => !same(member, was[i]));
  const edited = keysOf(was[index], now[index]);
  const field = Object.keys(MEMBER).find((key) => edited.includes(key));
  if (!field) return { key: 'performers', label: 'change who performs' };
  const alone = ['position', 'turn'].includes(field);
  const label = alone ? `${MEMBER[field]} ${nameOf(now[index].character)}` : MEMBER[field];
  return { key: `${index}-${field}`, label };
}

function shotChange(was, now, nameOf) {
  const edited = keysOf(was, now);
  if (edited.includes('audio')) {
    return { key: `audio-${now.audio}`, label: now.audio ? 'add recording' : 'remove recording' };
  }
  const field = Object.keys(SHOT).find((key) => edited.includes(key));
  if (field) return { key: field, label: SHOT[field] };
  return edited.includes('cast') ? castChange(was.cast, now.cast, nameOf) : { key: 'shot', label: 'change shot' };
}

function musicChange(was, now) {
  if (!was || !now || was.file !== now.file) return now ? 'add song' : 'remove song';
  return 'change song settings';
}

/**
 * { key, label, shot }: what changed, in words that follow "Undo", and the shot it was in. Nothing when the two
 * storyboards are the same. Edits with one key are one kind of edit to one thing, such as typing in a title.
 */
export function changed(before, after, characters = {}) {
  const nameOf = (character) => characters[character]?.name ?? words(character);
  const numberIn = (board, id) => board.shots.findIndex((shot) => shot.id === id) + 1;
  const ids = (board) => board.shots.map((shot) => shot.id);
  const added = ids(after).find((id) => !ids(before).includes(id));
  if (added) return { key: `add-${added}`, label: 'add shot', shot: added };
  const removed = ids(before).find((id) => !ids(after).includes(id));
  if (removed) {
    return { key: `delete-${removed}`, label: `delete shot ${numberIn(before, removed)}`, shot: removed };
  }
  if (!same(ids(before), ids(after))) {
    // The one that moved is the one the others keep their order without.
    const without = (board, id) => ids(board).filter((other) => other !== id);
    const moved = ids(before).find((id) => same(without(before, id), without(after, id)));
    return { key: `order-${moved}`, label: `move shot ${numberIn(before, moved)}`, shot: moved };
  }
  const at = after.shots.findIndex((shot, i) => !same(shot, before.shots[i]));
  if (at !== -1) {
    const { key, label } = shotChange(before.shots[at], after.shots[at], nameOf);
    const { id } = after.shots[at];
    return { key: `${id}-${key}`, label: `${label} in shot ${at + 1}`, shot: id };
  }
  const [field] = keysOf(before, after);
  if (!field) return null;
  const label = field === 'music' ? musicChange(before.music, after.music) : (VIDEO[field] ?? 'change video');
  return { key: `${field}-${label}`, label, shot: null };
}
