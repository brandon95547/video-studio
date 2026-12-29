import { useEffect, useRef } from 'react';
import { api } from './api.js';

const EVERY = 1000; // milliseconds between questions
const MISSES = 3; // answers in a row that may go missing before the job counts as lost

/**
 * Asks the studio how a job is going, at once and then every second, while it waits or runs.
 * update(job) hears each answer on the way; end(job) hears the last; fail(error) hears a lost one.
 */
export function useJob(id, handlers) {
  const heard = useRef(handlers);
  useEffect(() => {
    heard.current = handlers;
  });
  useEffect(() => {
    if (!id) return undefined;
    let timer;
    let over = false;
    let missed = 0;
    const ask = async () => {
      let now;
      try {
        now = await api(`/jobs/${id}`);
      } catch (e) {
        if (over) return;
        missed += 1;
        if (missed < MISSES) timer = setTimeout(ask, EVERY);
        else heard.current.fail(e);
        return;
      }
      if (over) return;
      missed = 0;
      if (now.state === 'waiting' || now.state === 'running') {
        heard.current.update(now);
        timer = setTimeout(ask, EVERY);
      } else {
        heard.current.end(now);
      }
    };
    ask();
    return () => {
      over = true;
      clearTimeout(timer);
    };
  }, [id]);
}
