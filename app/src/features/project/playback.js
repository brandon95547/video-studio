import { useCallback, useEffect, useRef, useState } from 'react';
import { shotAt, timing } from './board.js';

/*
 * A moment is a shot and how many seconds into it: { shot, offset }. It stays true when other shots change length.
 * A draft can be older than the storyboard, so it has its own list of shots: parts, [[shot id, seconds], …].
 */

/** Where a moment is in a draft, in seconds. A shot the draft doesn't have yet starts where the next one it has does. */
export function inDraft(parts, ids, { shot, offset }) {
  const startOf = (id) => {
    let start = 0;
    for (const [key, seconds] of parts) {
      if (key === id) return { start, seconds };
      start += seconds;
    }
    return null;
  };
  const own = startOf(shot);
  if (own) return own.start + Math.min(offset, own.seconds);
  const next = ids.slice(ids.indexOf(shot) + 1).find(startOf);
  return next ? startOf(next).start : 0;
}

/** The moment a draft shows at a time. A shot deleted since counts as the end of the one before it. */
export function fromDraft(parts, ids, time) {
  let start = 0;
  let last = { shot: ids[0], offset: 0 };
  for (const [shot, seconds] of parts) {
    const here = ids.includes(shot);
    if (here) last = { shot, offset: Math.min(time - start, seconds) };
    start += seconds;
    if (time < start) return last;
    if (here) last = { shot, offset: Infinity };
  }
  return last;
}

/**
 * The moment the workspace is at, and playing the draft from it. Selecting another shot goes to its start;
 * going to a moment selects the shot there. made: the draft, { url, shots }.
 */
export function usePlayback({ board, heard, sel, setSel, made }) {
  const video = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [moment, setMoment] = useState({ shot: sel.shot, offset: 0 });
  const times = timing(board, heard);
  const ids = board.shots.map((shot) => shot.id);
  const parts = made?.shots ?? ids.map((id, i) => [id, times.lengths[i]]);
  const timeOf = ({ shot, offset }) => {
    const at = ids.indexOf(shot);
    return times.starts[at] + Math.min(offset, times.lengths[at]);
  };
  const time = timeOf(moment.shot === sel.shot ? moment : { shot: sel.shot, offset: 0 });

  const place = (next) => {
    setMoment(next);
    if (video.current) video.current.currentTime = inDraft(parts, ids, next);
  };
  const select = (next) => {
    if (next.shot !== sel.shot) place({ shot: next.shot, offset: 0 });
    setSel(next);
  };
  const seek = (to) => {
    const time = Math.max(0, Math.min(times.total, to));
    const at = shotAt(times, time);
    const shot = ids[at];
    // Music and captions run through the whole video, so they stay selected.
    const kind = ['music', 'captions'].includes(sel.kind) ? sel.kind : 'shot';
    if (shot !== sel.shot) setSel({ kind, shot });
    place({ shot, offset: time - times.starts[at] });
  };

  // What the video shows right now, asked for on every frame while it plays.
  const look = () => (video.current ? timeOf(fromDraft(parts, ids, video.current.currentTime)) : time);
  const looking = useRef(look);
  useEffect(() => {
    looking.current = look;
  });
  const now = useCallback(() => looking.current(), []);

  const play = () => {
    if (!made?.url) return;
    if (time > times.total - 0.05) seek(0);
    setPlaying(true);
  };
  const stop = () => {
    seek(look());
    setPlaying(false);
  };
  return {
    times,
    time,
    playing: playing && Boolean(made?.url),
    now,
    select,
    seek,
    toggle: () => (playing ? stop() : play()),
    stop,
    /** For the video that plays: it starts at the moment, and stops at the end. */
    player: {
      ref: video,
      onLoadedMetadata: () => place(moment),
      onEnded: () => {
        seek(times.total);
        setPlaying(false);
      },
    },
  };
}

/**
 * The time, following the video while it plays. Only the part that calls this draws again, and only when
 * what `pick` makes of the time changes.
 */
export function useNow({ playing, now, time }, pick) {
  const [live, setLive] = useState(null);
  const picking = useRef(pick);
  useEffect(() => {
    picking.current = pick;
  });
  useEffect(() => {
    if (!playing) return;
    let frame;
    const tick = () => {
      setLive(picking.current(now()));
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      setLive(null);
    };
  }, [playing, now]);
  return playing && live !== null ? live : pick(time);
}
