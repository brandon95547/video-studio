import { describe, expect, it } from 'vitest';
import { countSubjects, doubts, fileProblem } from './checkPicture.js';

const SIDE = 64;
const WHITE = [255, 255, 255, 255];
const CLEAR = [0, 0, 0, 0];

// A square picture of one background, with dark blocks on it: [left, top, width, height].
function drawn(blocks, background = WHITE) {
  const rgba = new Uint8ClampedArray(SIDE * SIDE * 4);
  for (let i = 0; i < SIDE * SIDE; i++) rgba.set(background, i * 4);
  for (const [left, top, wide, tall] of blocks) {
    for (let y = top; y < top + tall; y++) {
      for (let x = left; x < left + wide; x++) rgba.set([40, 60, 90, 255], (y * SIDE + x) * 4);
    }
  }
  return rgba;
}
const count = (rgba) => countSubjects(rgba, SIDE, SIDE);

describe('checking a picture before it is sent', () => {
  it('takes only PNG, JPEG and WebP, up to the size limit', () => {
    expect(fileProblem({ type: 'image/png', size: 1000 })).toBe('');
    expect(fileProblem({ type: 'image/gif', size: 1000 })).toContain('PNG, JPEG or WebP');
    expect(fileProblem({ type: 'image/jpeg', size: 26_000_000 })).toContain('over 25 MB');
  });

  it('counts the separate things on a plain or see-through background', () => {
    expect(count(drawn([[24, 8, 16, 48]]))).toBe(1);
    expect(
      count(
        drawn([
          [8, 8, 16, 48],
          [40, 8, 16, 48],
        ]),
      ),
    ).toBe(2);
    expect(
      count(
        drawn(
          [
            [8, 8, 16, 48],
            [40, 8, 16, 48],
          ],
          CLEAR,
        ),
      ),
    ).toBe(2);
    expect(count(drawn([]))).toBe(0);
  });

  it('leaves small things beside the subject out of the count', () => {
    expect(
      count(
        drawn([
          [20, 8, 24, 48],
          [52, 4, 4, 4],
        ]),
      ),
    ).toBe(1);
  });

  it('says nothing about a busy background', () => {
    const rgba = drawn([]);
    for (let i = 0; i < SIDE * SIDE; i++) rgba.set([(i * 97) % 256, (i * 53) % 256, (i * 31) % 256, 255], i * 4);
    expect(count(rgba)).toBe(null);
  });

  it('warns of a small picture and of more than one thing', () => {
    expect(doubts(800, 900, 1)).toEqual([]);
    expect(doubts(800, 900, null)).toEqual([]);
    expect(doubts(300, 900, 2)).toHaveLength(2);
  });
});
