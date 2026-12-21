import { useEffect, useRef, useState } from 'react';

const SIDES = 8;
const STEP = 40; // pixels of drag that turn it one side
export const turnUrl = (name, side, version = 0) => `/api/figures/${name}/turn-${side}.webp?v=${version}`;

/** A character's own model, seen from eight sides. It faces front, and turns only when someone drags it. */
export default function Turntable({ name, title, version = 0 }) {
  const [side, setSide] = useState(0);
  const drag = useRef(null); // where the drag started, and the side it started from
  useEffect(() => {
    for (let s = 0; s < SIDES; s++) new Image().src = turnUrl(name, s, version);
  }, [name, version]);
  const turn = (e) => {
    if (!drag.current) return;
    const steps = Math.round((e.clientX - drag.current.x) / STEP);
    setSide((((drag.current.side - steps) % SIDES) + SIDES) % SIDES);
  };
  return (
    <div className="turntable">
      <img
        src={turnUrl(name, side, version)}
        alt={`${title}, seen from all around`}
        width="480"
        height="480"
        draggable={false}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = { x: e.clientX, side };
        }}
        onPointerMove={turn}
        onPointerUp={() => (drag.current = null)}
        onPointerCancel={() => (drag.current = null)}
      />
      <label className="slider">
        <span className="sr-only">Turn {title}</span>
        <input
          type="range"
          min={0}
          max={SIDES - 1}
          step={1}
          value={side}
          onChange={(e) => setSide(Number(e.target.value))}
        />
        <output>{side * (360 / SIDES)}°</output>
      </label>
    </div>
  );
}
