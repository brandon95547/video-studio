import { expect, test } from 'vitest';
import { hasEnded, sorted, withJob } from './renders.js';

const job = (id, state, project = id, quality = 'draft') => ({ id, state, project, quality });

test('jobs are told apart by where they are', () => {
  const [a, b, c] = [job('a', 'running'), job('b', 'waiting'), job('c', 'failed')];
  expect(sorted([a, b, c])).toEqual({ making: [a], waiting: [b], failed: [c] });
});

test('a job has ended when it is gone or has failed, not when its turn comes', () => {
  expect(hasEnded([job('a', 'waiting')], [job('a', 'running')])).toBe(false);
  expect(hasEnded([job('a', 'running')], [])).toBe(true);
  expect(hasEnded([job('a', 'running')], [job('a', 'failed')])).toBe(true);
  expect(hasEnded([job('a', 'failed')], [])).toBe(false);
  expect(hasEnded([], [job('a', 'running')])).toBe(false);
});

test('a new try takes the place of the one that failed, at the end of the line', () => {
  const [failed, other, again] = [job('a', 'failed', 'one'), job('b', 'running', 'two'), job('c', 'waiting', 'one')];
  expect(withJob([failed, other], again)).toEqual([other, again]);
  const final = job('d', 'waiting', 'one', 'final');
  expect(withJob([failed, other], final)).toEqual([failed, other, final]);
});
