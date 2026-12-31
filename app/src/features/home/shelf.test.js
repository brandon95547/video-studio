import { expect, test } from 'vitest';
import { found, status } from './shelf.js';

const VIDEOS = [
  { title: 'Take 10', changed: 3, seconds: 5 },
  { title: 'Café tour', changed: 2, seconds: 60 },
  { title: 'take 2', changed: 1, seconds: 20 },
];
const titles = (search, order) => found(VIDEOS, search, order).map((video) => video.title);

test('a search finds every word of it, whatever the case and accents', () => {
  expect(titles('TAKE', 'edited')).toEqual(['Take 10', 'take 2']);
  expect(titles('tour cafe', 'edited')).toEqual(['Café tour']);
  expect(titles('take tour', 'edited')).toEqual([]);
  expect(titles('  ', 'edited')).toHaveLength(3);
});

test('videos can be put in order', () => {
  expect(titles('', 'title')).toEqual(['Café tour', 'take 2', 'Take 10']);
  expect(titles('', 'length')).toEqual(['Café tour', 'take 2', 'Take 10']);
  expect(VIDEOS[0].title).toBe('Take 10'); // the list it was given stays as it was
});

test('a card says where its video stands, and what is going on now before that', () => {
  const job = { project: 'one', quality: 'draft', state: 'running', done: 2, total: 5 };
  expect(status(undefined, [], 'one')).toBeUndefined();
  expect(status('draft', [job], 'two').word).toBe('Draft ready');
  expect(status('changed', [job], 'one').word).toBe('Making the draft 40%');
  expect(status('changed', [{ ...job, total: 0 }], 'one').word).toBe('Making the draft');
  expect(status('changed', [{ ...job, state: 'waiting' }], 'one').word).toBe('Waiting');
  expect(status('changed', [{ ...job, state: 'failed' }], 'one').word).toBe('The draft failed');
});
