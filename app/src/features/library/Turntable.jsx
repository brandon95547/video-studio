import { useEffect, useState } from 'react';

const SIDES = 8;
export const turnUrl = (name, side, version = 0) => `/api/figures/${name}/turn-${side}.webp?v=${version}`;

/** A figure made from a picture, seen from eight sides. It turns by itself until someone turns it. */
export default function Turntable({ name, title, version = 0 }) {
  const [side, setSide] = useState(0);
  const [held, setHeld] = useState(false);
  useEffect(() => {
    for (let s = 0; s < SIDES; s++) new Image().src = turnUrl(name, s, version);
  }, [name, version]);
  useEffect(() => {
    if (held) return undefined;
    const timer = setInterval(() => setSide((s) => (s + 1) % SIDES), 450);
    return () => clearInterval(timer);
  }, [held]);
  return (
    <div className="turntable">
      <img src={turnUrl(name, side, version)} alt={`${title}, seen from all around`} width="480" height="480" />
      <label className="slider">
        <span className="sr-only">Turn {title}</span>
        <input
          type="range"
          min={0}
          max={SIDES - 1}
          step={1}
          value={side}
          onChange={(e) => {
            setHeld(true);
            setSide(Number(e.target.value));
          }}
        />
        <output>{side * (360 / SIDES)}°</output>
      </label>
    </div>
  );
}
