import { useState } from 'react';
import { moveShot, placeShot, shotName, trimShot } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Clip } from './Clip.jsx';

const SHOT = 'application/x-studio-shot'; // what a dragged shot carries
const GRIP = 28; // pixels a clip needs before its edge can be taken without taking the whole clip

/** The shots in order. Drag one to move it, or its right edge to change its length. */
export function ShotTrack({ scale, onTrim }) {
  const { board, change, sel, select, stills, playback } = useWorkspace();
  const { lengths, starts, total } = playback.times;
  const [dropAt, setDropAt] = useState(null);

  // Where a dragged shot would land: before the shot whose middle is right of the pointer.
  const placeAt = (e) => {
    const x = (e.clientX - e.currentTarget.getBoundingClientRect().left) / scale;
    const before = starts.findIndex((start, i) => start + lengths[i] / 2 > x);
    return before === -1 ? board.shots.length : before;
  };
  const drop = (e) => {
    const id = e.dataTransfer.getData(SHOT);
    const to = placeAt(e);
    setDropAt(null);
    if (!id) return;
    e.preventDefault();
    const from = board.shots.findIndex((s) => s.id === id);
    change((b) => placeShot(b, id, to > from ? to - 1 : to));
  };

  const trim = (e, shot, length) => {
    if (e.button) return;
    e.preventDefault();
    onTrim(); // the scale stays as it is under the pointer
    select({ kind: 'shot', shot: shot.id });
    const from = e.clientX;
    const move = (now) => change((b) => trimShot(b, shot.id, length + (now.clientX - from) / scale));
    const end = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', end);
      window.removeEventListener('pointercancel', end);
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', end);
    window.addEventListener('pointercancel', end);
  };

  return (
    <div
      className="track shots"
      onDragOver={(e) => {
        if (!e.dataTransfer.types.includes(SHOT)) return;
        e.preventDefault();
        setDropAt(placeAt(e));
      }}
      onDragLeave={() => setDropAt(null)}
      onDrop={drop}
    >
      {board.shots.map((s, i) => {
        const name = shotName(s, i + 1);
        const length = `${lengths[i].toFixed(1)} s`;
        return (
          <Clip
            key={s.id}
            kind="shot"
            on={{ kind: 'shot', shot: s.id }}
            left={starts[i] * scale}
            width={lengths[i] * scale}
            chosen={['shot', 'member'].includes(sel.kind) && sel.shot === s.id}
            label={`Shot ${i + 1}: ${name} (Alt and an arrow key move it)`}
            title={`${i + 1} · ${name}, ${length}`}
            draggable
            onDragStart={(e) => {
              e.dataTransfer.setData(SHOT, s.id);
              e.dataTransfer.effectAllowed = 'move';
            }}
            onKeyDown={(e) => {
              if (!e.altKey || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
              e.preventDefault();
              change((b) => moveShot(b, s.id, e.key === 'ArrowLeft' ? -1 : 1));
            }}
          >
            {stills.stills[s.id] && <img src={stills.stills[s.id]} alt="" className={board.format} />}
            <span className="clip-words">
              <strong>
                {i + 1} · {name}
              </strong>
              <span>{length}</span>
            </span>
          </Clip>
        );
      })}
      {/* For the pointer only: from the keyboard, the length is set in the inspector. */}
      {board.shots.map(
        (s, i) =>
          !s.audio &&
          lengths[i] * scale >= GRIP && (
            <span
              key={s.id}
              className="trim"
              style={{ left: (starts[i] + lengths[i]) * scale }}
              title="Drag to change its length"
              aria-hidden="true"
              onPointerDown={(e) => trim(e, s, lengths[i])}
            />
          ),
      )}
      {dropAt !== null && <span className="drop-line" style={{ left: (starts[dropAt] ?? total) * scale - 2 }} />}
    </div>
  );
}
