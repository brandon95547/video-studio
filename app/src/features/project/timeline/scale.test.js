import { describe, expect, test } from 'vitest';
import { bars, fitting, ROOM, scaleOf, sliderOf, ticks, zoomAt } from './scale.js';

describe('zoom', () => {
  test('fit shows the whole video, with room after it', () => {
    expect(75 * scaleOf('fit', 75, 900) + ROOM).toBeCloseTo(900);
  });

  test('a long video opens readable, a short one fills the width', () => {
    expect(scaleOf('open', 600, 900)).toBe(16);
    expect(scaleOf('open', 10, 900)).toBe(fitting(10, 900));
  });

  test('the slider goes from all of it to the closest and back', () => {
    const fit = fitting(75, 900);
    expect(zoomAt(0, fit)).toBe('fit');
    expect(zoomAt(100, fit)).toBeCloseTo(240);
    expect(sliderOf(zoomAt(40, fit), fit)).toBe(40);
  });
});

describe('the ruler', () => {
  test('numbers are never closer than they can be read', () => {
    for (const scale of [2, 12, 30, 60, 240]) {
      const big = ticks(300, scale).filter((tick) => tick.big);
      expect((big[1].at - big[0].at) * scale).toBeGreaterThanOrEqual(56);
    }
  });

  test('marks go to the end', () => {
    expect(ticks(75, 12).at(-1)).toEqual({ at: 75, big: true });
  });
});

describe('the bars of a sound', () => {
  const second = Array(20).fill(50);

  test('show the loudest of what they cover', () => {
    expect(bars([...second, ...Array(20).fill(100)], { seconds: 2, width: 16 })).toEqual([50, 50, 100, 100]);
  });

  test('are flat after the sound ends, unless it starts over', () => {
    expect(bars(second, { seconds: 2, width: 16 })).toEqual([50, 50, 0, 0]);
    expect(bars(second, { seconds: 2, width: 16, loop: true })).toEqual([50, 50, 50, 50]);
  });
});
