import { describe, expect, test } from 'vitest';
import * as b from './board.js';

const board = () => ({
  title: 'T',
  shots: [
    { id: 'hello', seconds: 3, line: 'Hi', cast: [{ character: 'milo' }, { character: 'nova' }] },
    { id: 'shot-2', seconds: 2, line: '', cast: [] },
  ],
});
const voice = { audio: 'hello-12345678.wav', seconds: 4.2 };
const face = { audio: 'hello-abcdef12.wav', seconds: 5, performance: 'hello-abcdef12' };

describe('shots', () => {
  test('a new shot keeps the cast but not the words or the recording', () => {
    const made = b.addShot(b.setRecording(board(), 'hello', voice), 'hello').shots;
    expect(made.map((s) => s.id)).toEqual(['hello', 'shot-3', 'shot-2']);
    expect(made[1]).toMatchObject({ line: '', audio: null, seconds: 3 });
    expect(made[1].cast[0]).toEqual({ character: 'milo', performance: null });
  });

  test('moving stops at the ends', () => {
    expect(b.moveShot(board(), 'shot-2', -1).shots[0].id).toBe('shot-2');
    expect(b.moveShot(board(), 'hello', -1).shots[0].id).toBe('hello');
  });

  test('a shot dragged to a place lands there', () => {
    const three = b.addShot(board(), 'shot-2');
    expect(b.placeShot(three, 'shot-3', 0).shots.map((s) => s.id)).toEqual(['shot-3', 'hello', 'shot-2']);
    expect(b.placeShot(three, 'hello', 9).shots.map((s) => s.id)).toEqual(['shot-2', 'shot-3', 'hello']);
  });

  test('a shot lasts its own seconds, or as long as its recording', () => {
    const recorded = b.setRecording(board(), 'hello', voice).shots[0];
    expect(b.lengthOf(recorded, { [voice.audio]: 4.2 })).toBe(4.2);
    expect(b.lengthOf(board().shots[1], {})).toBe(2);
  });

  test('a shot is called by its first sentence', () => {
    expect(b.shotName({ line: 'Hi there. Welcome to the studio.' }, 1)).toBe('Hi there.');
    expect(b.shotName({ line: '', note: '' }, 2)).toBe('Shot 2');
    expect(b.shotName({ line: 'A'.repeat(40) }, 1)).toHaveLength(32);
  });
});

describe('recordings', () => {
  test('a voice sets the length and goes to the first character', () => {
    const shot = b.setRecording(board(), 'hello', voice).shots[0];
    expect(shot).toMatchObject({ audio: voice.audio, seconds: null });
    expect(b.performers(shot)).toEqual(['0']);
  });

  test('one filmed face can play everyone, and a retake keeps who plays it', () => {
    let next = b.setRecording(board(), 'hello', face);
    next = b.setPerformers(next, 'hello', ['0', '1'], b.recordingOf(next.shots[0]));
    next = b.setRecording(next, 'hello', { ...face, performance: 'hello-99999999' });
    expect(next.shots[0].cast.map((m) => m.performance)).toEqual(['hello-99999999', 'hello-99999999']);
  });

  test('a silent face video keeps its own length', () => {
    const shot = b.setRecording(board(), 'hello', { audio: null, seconds: 5, performance: 'x' }).shots[0];
    expect(shot).toMatchObject({ audio: null, seconds: 5 });
  });

  test('removing one leaves a shot that still has a length', () => {
    const next = b.clearRecording(b.setRecording(board(), 'hello', voice), 'hello');
    expect(next.shots[0]).toMatchObject({ audio: null, seconds: 3 });
    expect(b.performers(next.shots[0])).toEqual([]);
  });
});

test('the cast stands side by side as it grows and shrinks', () => {
  const places = (shown) => shown.shots[0].cast.map((m) => m.position[0]);
  const three = b.addMember(board(), 'hello', 'pip');
  expect(places(three)).toEqual([-1.2, 0, 1.2]);
  expect(places(b.removeMember(three, 'hello', 0))).toEqual([-0.6, 0.6]);
});

test('a video without an art style is in 3D, and changing it keeps the shots', () => {
  expect(b.styleOf(board())).toBe('3d');
  const made = b.editStyle(board(), 'anime');
  expect(b.styleOf(made)).toBe('anime');
  expect(made.shots).toEqual(board().shots);
});

describe('moves', () => {
  const moves = { walk: { name: 'Walk', travel: true }, jump: { name: 'Jump' } };
  const cast = (board) => board.shots[0].cast[0];

  test('the moves come after the actions, by their names', () => {
    expect(b.actionsFor({ name: 'Milo' }, moves).slice(-2)).toEqual([
      ['walk', 'Walk'],
      ['jump', 'Jump'],
    ]);
  });

  test('a character made from a picture can only stand or dance', () => {
    expect(b.actionsFor({ name: 'Raccoon', figure: true }, moves).map(([key]) => key)).toEqual(['idle', 'dance']);
  });

  test('putting a figure in a walker’s place makes it stand; a dancer’s place, it keeps dancing', () => {
    const characters = { raccoon: { figure: true }, milo: {} };
    const walking = b.setAction(board(), 'hello', 0, 'walk', moves);
    expect(cast(b.setCharacter(walking, 'hello', 0, 'raccoon', characters))).toMatchObject({
      character: 'raccoon',
      action: 'idle',
      to: null,
    });
    const dancing = b.setAction(board(), 'hello', 0, 'dance', moves);
    expect(cast(b.setCharacter(dancing, 'hello', 0, 'raccoon', characters)).action).toBe('dance');
    expect(cast(b.setCharacter(walking, 'hello', 0, 'milo', characters)).action).toBe('walk');
  });

  test('a figure with a skeleton fitted inside can try every move', () => {
    expect(b.actionsFor({ figure: true, skeleton: true }, moves).slice(-1)).toEqual([['jump', 'Jump']]);
  });

  test('a move that goes somewhere gets a place across the stage, and keeps it', () => {
    const walking = b.setAction(board(), 'hello', 0, 'walk', moves);
    expect(cast(walking)).toMatchObject({ action: 'walk', to: [2, 0] });
    const there = b.editMember(walking, 'hello', 0, { to: [-1, 0] });
    expect(cast(b.setAction(there, 'hello', 0, 'walk', moves)).to).toEqual([-1, 0]);
  });

  test('from the right of the stage it walks left', () => {
    const right = b.editMember(board(), 'hello', 0, { position: [1.6, 0] });
    expect(cast(b.setAction(right, 'hello', 0, 'walk', moves)).to).toEqual([-0.4, 0]);
  });

  test('a move that stays put drops the place it walked to', () => {
    const walking = b.setAction(board(), 'hello', 0, 'walk', moves);
    expect(cast(b.setAction(walking, 'hello', 0, 'jump', moves)).to).toBeNull();
  });
});

describe('moves', () => {
  const library = { walk: { name: 'Walk', travel: true }, clap: { name: 'Clap', about: 'Claps' } };
  test('are grouped as the Moves panel shows them', () => {
    const groups = b.movesInGroups({}, library);
    expect(groups.map(([name]) => name)).toEqual(['Basics', 'Go somewhere', 'In place']);
    expect(groups[2][1]).toEqual([['clap', 'Clap', 'Claps']]);
  });
  test('a figure from a picture only has the basics it can do', () => {
    expect(b.movesInGroups({ figure: true }, library)).toEqual([
      [
        'Basics',
        [
          ['idle', 'Stand', undefined],
          ['dance', 'Dance to the sound', undefined],
        ],
      ],
    ]);
  });
});

describe('time', () => {
  test('shots follow each other, each as long as its recording or its own seconds', () => {
    const times = b.timing(b.setRecording(board(), 'hello', voice), { [voice.audio]: 4.2 });
    expect(times).toEqual({ lengths: [4.2, 2], starts: [0, 4.2], total: 6.2 });
  });

  test('a moment belongs to the shot that has started', () => {
    const times = b.timing(board(), {});
    expect([-1, 0, 2.9, 3, 5, 99].map((time) => b.shotAt(times, time))).toEqual([0, 0, 0, 1, 1, 1]);
  });

  test('a trimmed shot lands on half seconds, within its limits', () => {
    const length = (seconds) => b.trimShot(board(), 'hello', seconds).shots[0].seconds;
    expect([4.2, 4.3, -3, 80].map(length)).toEqual([4, 4.5, 1, 20]);
  });

  test('a shot with a recording keeps its length', () => {
    const recorded = b.setRecording(board(), 'hello', voice);
    expect(b.trimShot(recorded, 'hello', 9)).toBe(recorded);
  });
});

describe('moving someone in the picture', () => {
  const walking = () => b.editMember(board(), 'hello', 0, { position: [0.5, -1], to: [1.6, 0] });

  test('they and the place they go to move together', () => {
    const [milo] = b.moveMember(walking(), 'hello', 0, -0.7).shots[0].cast;
    expect(milo).toMatchObject({ position: [-0.2, -1], to: [0.9, 0] });
    expect(b.moveMember(board(), 'hello', 1, 0.3).shots[0].cast[1]).toEqual({ character: 'nova', position: [0.3, 0] });
  });

  test('neither leaves the stage', () => {
    expect(b.shiftOf(walking().shots[0].cast[0], 3)).toBe(0.4);
    const still = walking();
    expect(b.moveMember(still, 'hello', 0, 0.02)).toBe(still);
  });
});
