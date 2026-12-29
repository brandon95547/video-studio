import { describe, expect, it } from 'vitest';
import { timeLeft } from '../../shared/names.js';
import { buildingJob, sendingJob, stopped } from './making.js';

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
    expect(stopped('build', 'picture')).toBe(
      'It stopped while building the model. Nothing you did caused it, and your picture is still here.',
    );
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
