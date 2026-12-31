import { expect, test } from 'vitest';
import { fromDraft, inDraft } from './playback.js';

const parts = [
  ['a', 3],
  ['b', 2],
  ['c', 4],
];
const same = ['a', 'b', 'c'];

test('a moment in the storyboard is found in the draft, and back', () => {
  expect(inDraft(parts, same, { shot: 'b', offset: 1.5 })).toBe(4.5);
  expect(fromDraft(parts, same, 4.5)).toEqual({ shot: 'b', offset: 1.5 });
});

test('a shot made longer since stops at the end of what the draft has of it', () => {
  expect(inDraft(parts, same, { shot: 'b', offset: 9 })).toBe(5);
});

test('a shot added since plays from the next one the draft has', () => {
  expect(inDraft(parts, ['a', 'new', 'b', 'c'], { shot: 'new', offset: 1 })).toBe(3);
  expect(inDraft(parts, ['a', 'b', 'c', 'new'], { shot: 'new', offset: 1 })).toBe(0);
});

test('while the draft shows a shot deleted since, the moment waits at the end of the one before', () => {
  expect(fromDraft(parts, ['a', 'c'], 4)).toEqual({ shot: 'a', offset: Infinity });
  expect(fromDraft(parts, ['b', 'c'], 1)).toEqual({ shot: 'b', offset: 0 });
});

test('the end of the draft is the end of its last shot', () => {
  expect(fromDraft(parts, same, 9)).toEqual({ shot: 'c', offset: Infinity });
});
