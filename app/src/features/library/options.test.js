import { expect, test } from 'vitest';
import { COLORS, EARS, EXTRAS, HAIR, SIZES, surprise } from './options.js';

test('a surprise look only uses what the server accepts', () => {
  for (let i = 0; i < 200; i++) {
    const made = surprise({ name: 'Sam', about: 'x' });
    expect(made.name).toBe('Sam');
    expect(HAIR.map(([k]) => k)).toContain(made.hair);
    expect(EARS.map(([k]) => k)).toContain(made.ears);
    for (const extra of made.extras) expect(EXTRAS.map(([k]) => k)).toContain(extra);
    for (const [key, , low, high] of SIZES) {
      expect(made[key]).toBeGreaterThanOrEqual(low);
      expect(made[key]).toBeLessThanOrEqual(high);
    }
    for (const [key] of COLORS) expect(made.colors[key]).toMatch(/^#[0-9a-f]{6}$/);
  }
});
