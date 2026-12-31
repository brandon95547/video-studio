import { useRef, useState } from 'react';
import { changed } from './changes.js';

/*
 * What can be undone and redone, the latest last. A step holds the storyboard to go back to, and what the edit was:
 * { board, key, label, shot, at }.
 */
export const EMPTY = { past: [], future: [] };
const ONE_STEP = 1000; // ms: a run of the same edit, such as typing or dragging a slider, is one step
const MOST = 100;

export function record({ past, future }, before, step, now) {
  const last = past.at(-1);
  if (last?.key === step.key && now - last.at < ONE_STEP && !future.length) {
    return { past: [...past.slice(0, -1), { ...last, at: now }], future };
  }
  return { past: [...past, { ...step, board: before, at: now }].slice(-MOST), future: [] };
}

/** Takes the last step from one list to the other: [the history after it, the step]. from: 'past' or 'future'. */
export function step(history, from, board) {
  const last = history[from].at(-1);
  const to = from === 'past' ? 'future' : 'past';
  const after = { [from]: history[from].slice(0, -1), [to]: [...history[to], { ...last, board, at: 0 }] };
  return [after, last];
}

/**
 * A storyboard's edits, with undo and redo. undo and redo hold what they would do in words, or nothing, and
 * `go` does it: go('past') undoes. onGo is told the shot it was in, the storyboard before and the one after.
 */
export function useHistory(draft, characters, onGo) {
  const [history, setHistory] = useState(EMPTY);
  const latest = useRef(EMPTY);
  const keep = (next) => {
    latest.current = next;
    setHistory(next);
  };
  const change = (edit) =>
    draft.change((before) => {
      const after = typeof edit === 'function' ? edit(before) : edit;
      const made = changed(before, after, characters);
      if (made) keep(record(latest.current, before, made, Date.now()));
      return after;
    });
  const go = (from) => {
    if (!latest.current[from].length) return;
    draft.change((before) => {
      const [next, last] = step(latest.current, from, before);
      keep(next);
      onGo(last.shot, before, last.board);
      return last.board;
    });
  };
  return { change, go, undo: history.past.at(-1)?.label, redo: history.future.at(-1)?.label };
}
