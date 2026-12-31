import { useEffect, useRef, useState } from 'react';
import { api } from '../../shared/api.js';

/**
 * The shots' pictures, drawn again after each save. The old ones stay until then. With them, where each character is
 * (places, by shot), and the storyboard they were drawn from.
 */
export function useStills(name, first, { value, saved, busy }) {
  const [stills, setStills] = useState(first);
  const [state, setState] = useState({ after: -1, error: '' });
  const [drawn, setDrawn] = useState({ places: {}, board: value });
  const latest = useRef(value);
  useEffect(() => {
    latest.current = value;
  });
  useEffect(() => {
    let old = false;
    const draw = async () => {
      const board = latest.current;
      const next = await api(`/projects/${name}/stills`);
      const places = await api(`/projects/${name}/places`);
      if (old) return;
      setStills(next);
      setDrawn({ places, board });
    };
    const done = (error) => !old && setState({ after: saved, error });
    draw().then(
      () => done(''),
      (e) => done(e.message),
    );
    return () => {
      old = true;
    };
  }, [name, saved]);
  return { stills, drawn, drawing: busy || state.after !== saved, error: state.error };
}

export function Still({ src, drawing }) {
  return src ? <img src={src} alt="" /> : <span className="muted">{drawing ? 'Drawing…' : 'No picture'}</span>;
}
