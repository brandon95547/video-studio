import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../shared/api.js';
import { useJob } from '../../shared/useJob.js';

/** The draft and the final made so far, and the one being made now. Asks again after each save and while work goes on. */
export function useVideos(name, { flush, saved }) {
  const [videos, setVideos] = useState(null);
  const [job, setJob] = useState(null);
  const [error, setError] = useState('');
  const asked = useRef(0); // only the latest answer counts
  const load = useCallback(() => {
    const turn = ++asked.current;
    return flush()
      .then(() => api(`/projects/${name}/videos`))
      .then(
        ({ job: now, ...made }) => {
          if (turn !== asked.current) return;
          setVideos(made);
          setJob(now);
        },
        (e) => setError(e.message),
      );
  }, [name, flush]);
  useEffect(() => {
    load();
  }, [load, saved]);

  useJob(job?.id, {
    update: setJob,
    end: (now) => {
      if (now.state === 'failed') setError(now.error);
      load();
    },
    fail: (e) => {
      setJob(null);
      setError(e.message);
    },
  });

  const make = async (quality) => {
    setError('');
    try {
      await flush();
      const made = await api(`/projects/${name}/videos`, { method: 'POST', json: { quality } });
      asked.current++;
      setJob(made);
    } catch (e) {
      setError(e.message);
    }
  };
  const reveal = (quality) =>
    api(`/projects/${name}/videos/reveal`, { method: 'POST', json: { quality } }).catch((e) => setError(e.message));
  return { videos, job, error, make, reveal, load };
}
