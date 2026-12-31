import { TOOLS } from './workspace.js';

/** Every key the workspace answers to, for the list of shortcuts: [keys, what they do]. */
export const SHORTCUTS = [
  [['Space'], 'Play the draft from here, or stop'],
  [['⌘', 'Z'], 'Undo'],
  [['⇧', '⌘', 'Z'], 'Redo'],
  [['⌘', 'K'], 'Find a shot, a tool or a page'],
  ...TOOLS.map(([, label], i) => [[String(i + 1)], `Open or close ${label}`]),
  [['←', '→'], 'Move the chosen shot, or the character focused in the picture'],
  [['Esc'], 'Close the open panel'],
  [['?'], 'Show this list'],
];
