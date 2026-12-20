import { useEffect, useRef } from 'react';
import { api } from './api.js';

/**
 * Asks the studio how a job is going, every second, while it waits or runs.
 * update(job) hears each answer on the way; end(job) hears the last; fail(error) hears a lost one.
 */
export function useJob(id, handlers) {
  const heard = useRef(handlers);
  useEffect(() => {
    heard.current = handlers;
  });
  useEffect(() => {
    if (!id) return undefined;
    const timer = setInterval(async () => {
      try {
        const now = await api(`/jobs/${id}`);
        if (now.state === 'waiting' || now.state === 'running') {
          heard.current.update(now);
          return;
        }
        clearInterval(timer);
        heard.current.end(now);
      } catch (e) {
        clearInterval(timer);
        heard.current.fail(e);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [id]);
}
