import { describe, expect, test } from 'vitest';
import * as b from './board.js';
import { changed } from './changes.js';
import { EMPTY, record, step } from './history.js';

const board = () => ({
  title: 'T',
  format: 'wide',
  shots: [
    { id: 'hello', seconds: 3, line: 'Hi', cast: [{ character: 'milo' }, { character: 'nova' }] },
    { id: 'shot-2', seconds: 2, line: '', cast: [] },
    { id: 'shot-3', seconds: 2, line: '', cast: [{ character: 'milo' }] },
  ],
});
const said = (after, before = board()) => changed(before, after, { milo: { name: 'Milo' } })?.label;

describe('what an edit did', () => {
  test.each([
    ['nothing', b.editShot(board(), 'hello', { line: 'Hi' }), undefined],
    ['the title', { ...board(), title: 'U' }, 'edit video title'],
    ['a style, set for the first time', b.editStyle(board(), 'clay'), 'change style'],
    ['a song', b.editMusic(board(), { file: 'a.wav' }), 'add song'],
    ['words', b.editShot(board(), 'shot-2', { line: 'Yes' }), 'edit words in shot 2'],
    ['a new shot', b.addShot(board(), 'hello'), 'add shot'],
    ['a deleted shot', b.removeShot(board(), 'shot-2'), 'delete shot 2'],
    ['a moved shot', b.placeShot(board(), 'hello', 2), 'move shot 1'],
    ['a recording', b.setRecording(board(), 'hello', { audio: 'x.wav', seconds: 1 }), 'add recording in shot 1'],
    ['a newcomer', b.addMember(board(), 'shot-2', 'milo'), 'add Milo in shot 2'],
    ['someone taken out', b.removeMember(board(), 'hello', 0), 'take out Milo in shot 1'],
    ['someone moved', b.moveMember(board(), 'hello', 0, 0.5), 'move Milo in shot 1'],
    ['a mood', b.editMember(board(), 'hello', 1, { mood: 'sad' }), 'change mood in shot 1'],
  ])('%s', (_, after, label) => expect(said(after)).toBe(label));
});

describe('the history', () => {
  const typing = { key: 'title', label: 'edit video title', shot: null };
  const add = { key: 'add-x', label: 'add shot', shot: 'x' };

  test('a run of the same edit is one step, back to before the run', () => {
    let history = record(EMPTY, 'A', typing, 5000);
    history = record(history, 'B', typing, 5400);
    history = record(history, 'C', typing, 6300);
    expect(history.past).toMatchObject([{ board: 'A' }]);
    expect(record(history, 'D', typing, 9000).past).toHaveLength(2);
    expect(record(history, 'D', add, 6400).past).toHaveLength(2);
  });

  test('undo and redo go back and forth, and a new edit ends the redo', () => {
    const [undone, back] = step(record(EMPTY, 'A', add, 5000), 'past', 'B');
    expect(back).toMatchObject({ board: 'A', label: 'add shot' });
    const [redone, again] = step(undone, 'future', 'A');
    expect(again).toMatchObject({ board: 'B', label: 'add shot' });
    expect(redone.past).toMatchObject([{ board: 'A' }]);
    expect(record(undone, 'A', typing, 5100).future).toEqual([]);
  });
});
