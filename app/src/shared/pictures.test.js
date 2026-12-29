import { expect, it } from 'vitest';
import { libraryPicture } from './pictures.js';

it('asks for every kind of character and scene the same way', () => {
  expect(libraryPicture('characters', 'gus')).toBe('/api/library/characters/gus/picture');
  expect(libraryPicture('scenes', 'bright-studio')).toBe('/api/library/scenes/bright-studio/picture');
});
