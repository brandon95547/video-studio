import { useEffect, useRef, useState } from 'react';
import { words } from '../../shared/names.js';
import { moveMember, PLACE, shiftOf } from './board.js';
import { useWorkspace } from './workspace.js';

const percent = (part) => `${(part * 100).toFixed(2)}%`;
const inside = (part) => Math.min(1, Math.max(0, part));
const placeOf = (member) => member.position?.[0] ?? 0;

/**
 * The characters in the picture. Click one to select them, drag them sideways to place them, or use ← and →.
 * The picture is drawn again after that; until then an outline shows where they will be.
 */
export default function Cast() {
  const { change, shot, sel, inspect, stills, library } = useWorkspace();
  const [drag, setDrag] = useState(null); // { index, by }: who is dragged, and how many meters so far
  const start = useRef(null);
  const dragging = Boolean(drag);

  useEffect(() => {
    if (!dragging) return;
    const cancel = (e) => {
      if (e.key !== 'Escape') return;
      e.stopPropagation(); // Escape also closes a panel
      start.current = null;
      setDrag(null);
    };
    window.addEventListener('keydown', cancel, true);
    return () => window.removeEventListener('keydown', cancel, true);
  }, [dragging]);

  // The picture may be of a storyboard before the last changes. With other people in it, its places say nothing.
  const { places, board: drawn } = stills.drawn;
  const seen = places[shot.id];
  const was = drawn.shots.find((s) => s.id === shot.id)?.cast ?? [];
  const known = seen?.cast.length === shot.cast.length && shot.cast.every((m, i) => m.character === was[i]?.character);
  if (!known || !(seen.meter > 0)) return null;

  const down = (e, index) => {
    if (e.button) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    start.current = { index, x: e.clientX, meter: seen.meter * e.currentTarget.parentElement.clientWidth };
  };
  const move = (e) => {
    if (!start.current) return;
    const { index, x, meter } = start.current;
    const by = shiftOf(shot.cast[index], (e.clientX - x) / meter);
    if (by || drag) setDrag({ index, by });
  };
  const up = () => {
    if (drag?.by) change((b) => moveMember(b, shot.id, drag.index, drag.by));
    start.current = null;
    setDrag(null);
  };
  const cancel = () => {
    start.current = null;
    setDrag(null);
  };
  const nudge = (e, index) => {
    const by = { ArrowLeft: -PLACE.step, ArrowRight: PLACE.step }[e.key];
    if (!by) return;
    e.preventDefault();
    change((b) => moveMember(b, shot.id, index, by));
  };
  return (
    <>
      {shot.cast.map((member, i) => {
        const who = library.characters[member.character]?.name ?? words(member.character);
        const moved = placeOf(member) - placeOf(was[i]) + (drag?.index === i ? drag.by : 0);
        const box = seen.cast[i];
        const left = inside(box.left + moved * seen.meter);
        const right = inside(box.right + moved * seen.meter);
        const top = inside(box.top);
        const chosen = sel.kind === 'member' && sel.index === i;
        return (
          <button
            key={i}
            type="button"
            className={`figure ${drag?.index === i ? 'dragged' : ''}`}
            style={{
              left: percent(left),
              top: percent(top),
              width: percent(right - left),
              height: percent(inside(box.bottom) - top),
            }}
            aria-label={who}
            aria-pressed={chosen}
            title={`${who}: click to select, drag to move`}
            onPointerDown={(e) => down(e, i)}
            onPointerMove={move}
            onPointerUp={up}
            onPointerCancel={cancel}
            onClick={() => inspect({ kind: 'member', shot: shot.id, index: i })}
            onKeyDown={(e) => nudge(e, i)}
          />
        );
      })}
      {dragging && shot.cast.length === 1 && (
        <span className="figure-note">
          The camera follows someone who is alone, so the scene will move behind them.
        </span>
      )}
    </>
  );
}
