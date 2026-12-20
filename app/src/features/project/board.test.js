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
