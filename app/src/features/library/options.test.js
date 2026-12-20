import { expect, test } from 'vitest';
import { COLORS, EARS, EXTRAS, HAIR, PERSON, SIZES, personOf, surprise } from './options.js';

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

test('every character is some person, with choices the server accepts', () => {
  for (const hair of HAIR.map(([k]) => k)) {
    const person = personOf({ hair });
    for (const [key, , options] of PERSON) expect(options.map(([k]) => k)).toContain(person[key]);
  }
  expect(personOf({ hair: 'long', person: { body: 'man' } }).body).toBe('man');
});
