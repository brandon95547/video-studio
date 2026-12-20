import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Something edited on screen and saved by itself a moment later, one save at a time.
 * `saved` counts the saves, so a screen can refresh what depends on them.
 */
export function useSaved(first, save) {
  const [value, setValue] = useState(first);
  const [state, setState] = useState({ saved: 0, busy: false, error: '' });
  const latest = useRef(first);
  const saver = useRef(save);
  const timer = useRef(0);
  const last = useRef(Promise.resolve());

  useEffect(() => {
    saver.current = save;
  });

  const flush = useCallback(() => {
    if (!timer.current) return last.current;
    clearTimeout(timer.current);
    timer.current = 0;
    last.current = last.current.then(async () => {
      try {
        await saver.current(latest.current);
        setState((s) => ({ saved: s.saved + 1, busy: Boolean(timer.current), error: '' }));
      } catch (error) {
        setState((s) => ({ ...s, busy: false, error: error.message }));
      }
    });
    return last.current;
  }, []);

  const change = useCallback(
    (edit) => {
      latest.current = typeof edit === 'function' ? edit(latest.current) : edit;
      setValue(latest.current);
      setState((s) => ({ ...s, busy: true }));
      clearTimeout(timer.current);
      timer.current = setTimeout(flush, 500);
    },
    [flush],
  );

  // Leaving the screen keeps the last change.
  useEffect(() => () => void flush(), [flush]);
  return { value, change, flush, ...state };
}
