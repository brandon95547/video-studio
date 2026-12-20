import { useEffect, useState } from 'react';
import { api } from '../../shared/api.js';

/** The shots' pictures, drawn again after each save. The old ones stay until then. */
export function useStills(name, first, { saved, busy }) {
  const [stills, setStills] = useState(first);
  const [state, setState] = useState({ drawn: -1, error: '' });
  useEffect(() => {
    let old = false;
    api(`/projects/${name}/stills`).then(
      (next) => {
        if (old) return;
        setStills(next);
        setState({ drawn: saved, error: '' });
      },
      (e) => !old && setState({ drawn: saved, error: e.message }),
    );
    return () => {
      old = true;
    };
  }, [name, saved]);
  return { stills, drawing: busy || state.drawn !== saved, error: state.error };
}

export function Still({ src, drawing }) {
  return src ? <img src={src} alt="" /> : <span className="muted">{drawing ? 'Drawing…' : 'No picture'}</span>;
}

/** The video's shots side by side, to choose one. */
export function Strip({ board, stills, drawing, chosen, onChoose }) {
  return (
    <div className="strip" role="group" aria-label="Shots">
      {board.shots.map((s, i) => (
        <button key={s.id} type="button" aria-pressed={s.id === chosen} onClick={() => onChoose(s.id)}>
          <span className={`frame ${board.format}`}>
            <Still src={stills[s.id]} drawing={drawing} />
          </span>
          <span>Shot {i + 1}</span>
        </button>
      ))}
    </div>
  );
}
