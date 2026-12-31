import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../../shared/api.js';
import { isGoing, reveal } from '../../shared/renders/renders.js';
import { useRenders } from '../../shared/renders/useRenders.js';

/** The draft and the final made so far, and the one being made now. Asks again after each save, and when one ends. */
export function useVideos(name, { flush, saved }) {
  const renders = useRenders();
  const [videos, setVideos] = useState(null);
  const [error, setError] = useState('');
  const asked = useRef(0); // only the latest answer counts
  const load = useCallback(() => {
    const turn = ++asked.current;
    return flush()
      .then(() => api(`/projects/${name}/videos`))
      .then(
        (made) => turn === asked.current && setVideos(made),
        (e) => setError(e.message),
      );
  }, [name, flush]);
  useEffect(() => {
    load();
  }, [load, saved, renders.ended]);

  const make = async (quality) => {
    setError('');
    try {
      await flush();
      renders.add(await api(`/projects/${name}/videos`, { method: 'POST', json: { quality } }));
    } catch (e) {
      setError(e.message);
    }
  };
  const job = renders.jobs.find((one) => one.project === name && isGoing(one));
  return {
    videos,
    job,
    error,
    make,
    load,
    renders,
    reveal: (kind) => reveal(name, kind).catch((e) => setError(e.message)),
  };
}
