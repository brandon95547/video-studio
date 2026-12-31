import { expect, test } from 'vitest';
import { PANES, readWidths, widthIn } from './panes.js';

const usual = { panel: PANES.panel.usual, inspector: PANES.inspector.usual };

test('a width stays between the least and the most', () => {
  expect([widthIn('panel', 10), widthIn('panel', 300.4), widthIn('panel', 9000)]).toEqual([288, 300, 480]);
});

test('widths are kept, and damaged ones are the usual', () => {
  expect(readWidths('{"panel":400}')).toEqual({ ...usual, panel: 400 });
  for (const text of [null, '', 'null', '{"panel":"wide"}']) expect(readWidths(text)).toEqual(usual);
});
