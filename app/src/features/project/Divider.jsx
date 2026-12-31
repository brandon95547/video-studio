import { useRef } from 'react';
import { PANES, widthIn } from './panes.js';

const STEP = 16;

/**
 * The line between a side pane and the middle: drag it, or use the arrow keys, to change the pane's width.
 * Home or a double-click puts the usual width back. side: which side of the middle the pane is on.
 */
export default function Divider({ pane, side, width, onWidth }) {
  const { label, min, max, usual } = PANES[pane];
  const drag = useRef(null);
  const wider = side === 'left' ? 1 : -1;

  const down = (e) => {
    if (e.button) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    // From the width it has: a small window can give a pane less than was asked for.
    drag.current = { x: e.clientX, from: e.currentTarget.parentElement.offsetWidth };
  };
  const move = (e) => {
    if (!drag.current) return;
    drag.current.to = widthIn(pane, drag.current.from + (e.clientX - drag.current.x) * wider);
    // Straight to the style, so the workspace isn't drawn again for every pixel.
    e.currentTarget.closest('.ws').style.setProperty(`--${pane}`, `${drag.current.to}px`);
  };
  const up = () => {
    if (drag.current?.to) onWidth(pane, drag.current.to);
    drag.current = null;
  };
  const key = (e) => {
    const to = { ArrowRight: width + STEP * wider, ArrowLeft: width - STEP * wider, Home: usual }[e.key];
    if (!to) return;
    e.preventDefault();
    onWidth(pane, to);
  };
  return (
    <div
      className={`divider at-${side}`}
      role="separator"
      tabIndex={0}
      aria-label={label}
      aria-orientation="vertical"
      aria-valuenow={width}
      aria-valuemin={min}
      aria-valuemax={max}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onDoubleClick={() => onWidth(pane, usual)}
      onKeyDown={key}
    />
  );
}
