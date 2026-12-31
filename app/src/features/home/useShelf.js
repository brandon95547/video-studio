import { useCallback, useEffect, useState } from 'react';
import { api } from '../../shared/api.js';

/** Every video, and then where each one stands, which takes longer to tell. ended: goes up when one is made. */
export function useShelf(ended) {
  const [projects, setProjects] = useState(null);
  const [standings, setStandings] = useState({});
  const [error, setError] = useState('');
  const [copied, setCopied] = useState('');
  const tell = (e) => setError(e.message);
  const load = useCallback(
    () =>
      api('/projects')
        .then((all) => {
          setProjects(all);
          return api('/standings').then(setStandings);
        })
        .catch(tell),
    [],
  );
  useEffect(() => {
    load();
  }, [load, ended]);

  const copy = (project) => {
    setError('');
    return api(`/projects/${project.name}/copy`, { method: 'POST' }).then((made) => {
      setCopied(`${made.title} was made.`);
      return load();
    }, tell);
  };
  const remove = (project) => api(`/projects/${project.name}`, { method: 'DELETE' }).then(load);
  return { projects, standings, error, copied, copy, remove };
}
