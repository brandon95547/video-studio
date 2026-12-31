import { useEffect, useRef } from 'react';
import { clock } from '../../../shared/names.js';
import { useNow } from '../playback.js';
import { useWorkspace } from '../workspace.js';
import { ticks } from './scale.js';

/** The time along the top. Its arrow keys go to another moment; the pointer is the timeline's. */
export function Ruler({ scale }) {
  const { time, times, seek } = useWorkspace().playback;
  const keys = { ArrowLeft: time - 1, ArrowRight: time + 1, Home: 0, End: times.total };
  return (
    <div
      className="track ruler"
      role="slider"
      tabIndex={0}
      aria-label="Moment in the video"
      aria-valuemin={0}
      aria-valuemax={times.total}
      aria-valuenow={time}
      aria-valuetext={`${clock(time)} of ${clock(times.total)}`}
      onKeyDown={(e) => {
        if (!(e.key in keys) || e.altKey || e.metaKey || e.ctrlKey) return;
        e.preventDefault();
        seek(keys[e.key]);
      }}
    >
      {ticks(times.total, scale).map(({ at, big }) => (
        <span key={at} className={`tick ${big ? 'big' : ''}`} style={{ left: at * scale }}>
          {big && clock(at)}
        </span>
      ))}
    </div>
  );
}

const EDGE = 24; // pixels kept between the marker and the edge it came in at

/** The marker of the moment. It is kept in view: the timeline scrolls when it leaves. */
export function Playhead({ scale }) {
  const { playback } = useWorkspace();
  const x = useNow(playback, (time) => time * scale);
  const marker = useRef(null);
  const { playing } = playback;
  useEffect(() => {
    const box = marker.current.closest('.tracks');
    if (x < box.scrollLeft) box.scrollLeft = x - EDGE;
    // Playing on, it comes back in at the left, so there is something ahead of it.
    else if (x > box.scrollLeft + box.clientWidth) box.scrollLeft = playing ? x - EDGE : x - box.clientWidth + EDGE;
  }, [x, playing]);
  return <span ref={marker} className="playhead" style={{ transform: `translateX(${x}px)` }} aria-hidden="true" />;
}
