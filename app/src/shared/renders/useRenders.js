import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api.js';
import { hasEnded, isGoing, withJob } from './renders.js';

const EVERY = 1000; // milliseconds between questions, while something is being made
const MISSES = 3; // answers in a row that may go missing before it says so

/**
 * The videos being made, waiting, and those that couldn't be made, of every project. ended: goes up each time one
 * ends, so a page can ask again for what it shows. add(job): one that was just started.
 */
export function useRenders() {
  const [jobs, setJobs] = useState([]);
  const [ended, setEnded] = useState(0);
  const [error, setError] = useState('');
  const known = useRef([]);
  const asked = useRef(0); // only the latest answer counts
  const missed = useRef(0);

  const load = useCallback(() => {
    const turn = ++asked.current;
    return api('/jobs').then(
      (now) => {
        if (turn !== asked.current) return;
        missed.current = 0;
        setError('');
        if (hasEnded(known.current, now)) setEnded((n) => n + 1);
        known.current = now;
        setJobs(now);
      },
      (e) => {
        missed.current += 1;
        if (missed.current >= MISSES) setError(e.message);
      },
    );
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  const busy = jobs.some(isGoing);
  useEffect(() => {
    if (!busy) return undefined;
    let over = false;
    let timer;
    const again = () => {
      timer = setTimeout(async () => {
        await load();
        if (!over) again();
      }, EVERY);
    };
    again();
    return () => {
      over = true;
      clearTimeout(timer);
    };
  }, [busy, load]);

  const add = (job) => {
    asked.current += 1; // an answer on its way doesn't know this one yet
    known.current = withJob(known.current, job);
    setJobs(known.current);
  };
  return { jobs, ended, error, load, add };
}
