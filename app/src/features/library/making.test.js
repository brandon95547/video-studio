import { describe, expect, it } from 'vitest';
import { timeLeft } from '../../shared/names.js';
import { buildingJob, followed, sendingJob, stopped, summary } from './making.js';

describe('making a character', () => {
  it('moves one bar from the sending to the end, never back', () => {
    const waiting = { state: 'waiting', done: 0, total: 0, step: null };
    const bar = [
      sendingJob(0, 'picture'),
      sendingJob(1, 'picture'),
      buildingJob(waiting),
      buildingJob({ state: 'running', done: 50, total: 100, step: 'build' }),
      buildingJob({ state: 'running', done: 100, total: 100, step: 'finish' }),
    ].map((job) => job.done / job.total);
    expect(bar).toEqual([...bar].sort((a, b) => a - b));
    expect(bar[0]).toBe(0);
    expect(bar.at(-1)).toBe(1);
  });

  it('is building while it waits its turn', () => {
    expect(buildingJob({ state: 'waiting', done: 0, total: 0, step: null }).step).toBe('build');
  });

  it('says where it stopped, and that the file is kept', () => {
    expect(stopped('build', 'picture', true)).toBe(
      'It stopped while building the model. Nothing you did caused it, and your picture is still here.',
    );
    expect(stopped('build', 'picture', false)).not.toContain('still here'); // the page was reloaded meanwhile
  });

  it('is followed again after a reload', () => {
    expect(followed({ quality: 'figure', title: 'Otter' })).toEqual({ what: 'picture', title: 'Otter', file: null });
    expect(followed({ quality: 'scan', title: 'Me' }).what).toBe('video');
  });

  it('is told in the top bar while it goes on and once it ends', () => {
    const run = { title: 'Otter' };
    expect(summary({ run: null, now: null, made: null, problem: null })).toBeNull();
    expect(summary({ run, now: { state: 'waiting', done: 5, total: 100 } }).word).toBe('Waiting');
    expect(summary({ run, now: { state: 'running', done: 42.6, total: 100 } }).label).toBe('Making Otter: 43%');
    expect(summary({ run, now: null, made: { key: 'otter' } }).label).toBe('Otter is ready');
    expect(summary({ run, now: null, made: null, problem: { text: 'No.' } }).word).toBe('Stopped');
  });
});

describe('the time left', () => {
  it('is said in steps of 5 seconds, once it can be told', () => {
    expect(timeLeft({ secondsLeft: null })).toBe('');
    expect(timeLeft({ secondsLeft: 81.2 })).toBe('about 1 min 25 s left');
    expect(timeLeft({ secondsLeft: 3 })).toBe('almost done');
    expect(timeLeft({ secondsLeft: 30, late: true })).toBe('taking longer than usual');
  });
});
