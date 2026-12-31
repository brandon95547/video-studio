/** Changes to a storyboard. Each takes a storyboard and returns a new one. */

export const FRAMINGS = [
  ['wide', 'Wide'],
  ['medium', 'Medium'],
  ['close', 'Close-up'],
];
export const MOVES = [
  ['still', 'Still'],
  ['push-in', 'Push in'],
  ['orbit', 'Circle'],
];
export const ACTIONS = [
  ['idle', 'Stand'],
  ['wave', 'Wave'],
  ['dance', 'Dance to the sound'],
];
/** What a character can do: the actions above, then the library's built-in moves. */
const actionsWith = (moves) => [...ACTIONS, ...Object.entries(moves).map(([key, move]) => [key, move.name])];
/** All a character made from a picture can do: it is one solid figure, unless a skeleton was fitted inside it. */
export const FIGURE_ACTIONS = ['idle', 'dance'];
const solid = (character) => character?.figure && !character.skeleton;
export const actionsFor = (character, moves) =>
  solid(character) ? ACTIONS.filter(([key]) => FIGURE_ACTIONS.includes(key)) : actionsWith(moves);
export const MOODS = [
  ['neutral', 'Neutral'],
  ['happy', 'Happy'],
  ['sad', 'Sad'],
  ['angry', 'Angry'],
  ['surprised', 'Surprised'],
  ['sleepy', 'Sleepy'],
];
export const CAPTIONS = [
  ['none', 'None'],
  ['highlight', 'Follow the words'],
  ['word', 'One word at a time'],
  ['box', 'Plain box'],
];
export const CAPTION_PLACES = [
  ['low', 'Low'],
  ['center', 'Center'],
];
export const FONTS = [
  ['rounded', 'Rounded'],
  ['clean', 'Clean'],
  ['impact', 'Impact'],
];
export const TITLE_PLACES = [
  ['top', 'Top'],
  ['center', 'Center'],
];
const tenth = (meters) => Math.round(meters * 10) / 10;

/** The art style of the video. The server has the same default (storyboard.py). */
export const styleOf = (board) => board.style ?? '3d';

export const editStyle = (board, style) => ({ ...board, style });

/** How the words on screen look. The server has the same defaults (storyboard.py). */
export const textOf = (board) => ({
  captions: 'none',
  place: 'low',
  font: 'rounded',
  color: '#ffd23f',
  ...board.text,
});

export const editText = (board, edit) => ({ ...board, text: { ...textOf(board), ...edit } });

/** The server has the same defaults (storyboard.py). */
export const editMusic = (board, edit) => ({
  ...board,
  music: { volume: 0.3, start: 0, duck: true, ...board.music, ...edit },
});

export const removeMusic = (board) => ({ ...board, music: null });

/** Where a character can stand, in meters from the middle, left to right. */
export const PLACE = { min: -2, max: 2, step: 0.1 };

/** How far a character can really be moved sideways when asked for `by`: they and where they go stay on the stage. */
export function shiftOf(member, by) {
  const places = [member.position?.[0] ?? 0, ...(member.to ? [member.to[0]] : [])];
  const least = Math.min(0, PLACE.min - Math.min(...places));
  const most = Math.max(0, PLACE.max - Math.max(...places));
  return tenth(Math.min(most, Math.max(least, by)));
}

/** Moves a character sideways, and the place they go to with them. */
export function moveMember(board, id, index, by) {
  const member = board.shots.find((s) => s.id === id).cast[index];
  const shift = shiftOf(member, by);
  if (!shift) return board;
  const moved = ([x, y]) => [tenth(x + shift), y];
  const to = member.to ? { to: moved(member.to) } : {};
  return editMember(board, id, index, { position: moved(member.position ?? [0, 0]), ...to });
}

export const MAX_CAST = 3;
export const SILENT_SECONDS = 3;

const nextId = (board) => {
  const used = board.shots.map((s) => Number(/^shot-(\d+)$/.exec(s.id)?.[1] ?? 0));
  return `shot-${Math.max(board.shots.length, ...used) + 1}`;
};

const withoutRecording = (shot) => ({
  ...shot,
  audio: null,
  seconds: shot.seconds ?? SILENT_SECONDS,
  cast: shot.cast.map((m) => ({ ...m, performance: null })),
});

export const editShot = (board, id, edit) => ({
  ...board,
  shots: board.shots.map((s) => (s.id === id ? { ...s, ...(typeof edit === 'function' ? edit(s) : edit) } : s)),
});

export const editMember = (board, id, index, edit) =>
  editShot(board, id, (s) => ({ cast: s.cast.map((m, i) => (i === index ? { ...m, ...edit } : m)) }));

/**
 * A move that goes somewhere (walk, run…) needs a place to go to, and only such a move has
 * one: the server checks the same (storyboard.py). A new place is a little way across the stage.
 */
export function setAction(board, id, index, action, moves) {
  const member = board.shots.find((s) => s.id === id).cast[index];
  const [x, y] = member.position ?? [0, 0];
  const across = tenth(x > 0 ? x - 2 : x + 2);
  const to = moves[action]?.travel ? (member.to ?? [across, y]) : null;
  return editMember(board, id, index, { action, to });
}

/** Puts another character in a cast's place. One made from a picture stands, if it can't do what the last one did. */
export function setCharacter(board, id, index, key, characters) {
  const member = board.shots.find((s) => s.id === id).cast[index];
  const stays = !solid(characters[key]) || FIGURE_ACTIONS.includes(member.action ?? 'idle');
  return editMember(board, id, index, stays ? { character: key } : { character: key, action: 'idle', to: null });
}

/** A new shot after another, with the same scene and cast, and nothing said yet. */
export function addShot(board, after) {
  const at = board.shots.findIndex((s) => s.id === after);
  const like = board.shots[at];
  const made = { ...withoutRecording(like), id: nextId(board), note: '', line: '', title: '', seconds: SILENT_SECONDS };
  return { ...board, shots: board.shots.toSpliced(at + 1, 0, made) };
}

export const removeShot = (board, id) => ({ ...board, shots: board.shots.filter((s) => s.id !== id) });

/** Moves a shot earlier (by -1) or later (by 1). */
export const moveShot = (board, id, by) => placeShot(board, id, board.shots.findIndex((s) => s.id === id) + by);

/** Who performs a recording: the ones who did before, or else the first in the shot. */
export const performers = (shot) => shot.cast.flatMap((member, index) => (member.performance ? [String(index)] : []));

const perform = (shot, indexes, performance) =>
  shot.cast.map((m, i) => ({ ...m, performance: indexes.includes(String(i)) ? performance : null }));

/** Puts a new recording on a shot. The shot becomes as long as what was recorded. */
export function setRecording(board, id, made) {
  return editShot(board, id, (shot) => {
    const before = performers(shot);
    return {
      audio: made.audio,
      seconds: made.audio ? null : made.seconds,
      cast: perform(shot, before.length ? before : ['0'], made.performance ?? 'sound'),
    };
  });
}

export const recordingOf = (shot) =>
  shot.cast.find((m) => m.performance && m.performance !== 'sound')?.performance ?? (shot.audio ? 'sound' : null);

export const setPerformers = (board, id, indexes, performance) =>
  editShot(board, id, (shot) => ({ cast: perform(shot, indexes, performance) }));

export const clearRecording = (board, id) => editShot(board, id, withoutRecording);

const APART = 1.2; // a head's width and a little air

/** Stands the cast side by side, in the order they came in. */
const lineUp = (cast) =>
  cast.map((m, i) => ({ ...m, position: [Number(((i - (cast.length - 1) / 2) * APART).toFixed(2)), 0] }));

export const addMember = (board, id, character) =>
  editShot(board, id, (shot) => ({ cast: lineUp([...shot.cast, { character, performance: null }]) }));

export const removeMember = (board, id, index) =>
  editShot(board, id, (shot) => ({ cast: lineUp(shot.cast.filter((_, i) => i !== index)) }));

/** How long a shot lasts: its own seconds, or as long as its recording. heard: { file: seconds }. */
export const lengthOf = (shot, heard) => shot.seconds ?? heard[shot.audio] ?? SILENT_SECONDS;

/** Where each shot falls in the video, in seconds: { lengths, starts, total }. */
export function timing(board, heard) {
  const lengths = board.shots.map((shot) => lengthOf(shot, heard));
  const starts = [];
  let total = 0;
  for (const length of lengths) {
    starts.push(total);
    total += length;
  }
  return { lengths, starts, total };
}

/** The number of the shot on screen at a moment, counted from 0. */
export const shotAt = ({ starts }, time) =>
  Math.max(
    0,
    starts.findLastIndex((start) => start <= time),
  );

/** How long a shot without a recording can be, in seconds. */
export const LENGTH = { min: 1, max: 20, step: 0.5 };

/** Gives a shot another length. One with a recording stays as long as that. */
export function trimShot(board, id, seconds) {
  const { min, max, step } = LENGTH;
  const length = Math.min(max, Math.max(min, Math.round(seconds / step) * step));
  const shot = board.shots.find((s) => s.id === id);
  return shot.audio || shot.seconds === length ? board : editShot(board, id, { seconds: length });
}

/** What to call a shot: the start of what is said, or what happens, or its number. */
export function shotName(shot, number) {
  const text = (shot.line || shot.note || '').trim();
  if (!text) return `Shot ${number}`;
  const first = text.split(/(?<=[.!?])\s/)[0];
  return first.length > 32 ? `${first.slice(0, 31).trimEnd()}…` : first;
}

/** Moves a shot to another place in the video, counted from 0. */
export function placeShot(board, id, to) {
  const at = board.shots.findIndex((s) => s.id === id);
  const place = Math.max(0, Math.min(board.shots.length - 1, to));
  if (at === place) return board;
  return { ...board, shots: board.shots.toSpliced(at, 1).toSpliced(place, 0, board.shots[at]) };
}

/** The actions a character can do, in the groups the Moves panel shows them in. */
export function movesInGroups(character, moves) {
  const can = actionsFor(character, moves);
  const basics = ACTIONS.map(([key]) => key);
  const group = (test) => can.filter(([key]) => test(key)).map(([key, name]) => [key, name, moves[key]?.about]);
  return [
    ['Basics', group((key) => basics.includes(key))],
    ['Go somewhere', group((key) => !basics.includes(key) && moves[key]?.travel)],
    ['In place', group((key) => !basics.includes(key) && !moves[key]?.travel)],
  ].filter(([, list]) => list.length);
}
