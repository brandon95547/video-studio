import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Button } from '../../../shared/ui/controls.jsx';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { addShot } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Playhead, Ruler } from './Ruler.jsx';
import { fitting, ROOM, scaleOf, sliderOf, zoomAt } from './scale.js';
import { ShotTrack } from './ShotTrack.jsx';
import { MusicTrack, VoiceTrack } from './SoundTracks.jsx';
import { CaptionTrack, TitleTrack } from './WordTracks.jsx';
import './timeline.css';

const TRACKS = [
  ['Shots', 'film', ShotTrack],
  ['Voice', 'mic', VoiceTrack],
  ['Music', 'music', MusicTrack],
  ['Titles', 'type', TitleTrack],
  ['Captions', 'caption', CaptionTrack],
];

/** The width of the part that scrolls, as the window and the panels change it. */
function useWidth(box) {
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const watch = new ResizeObserver(() => box.current && setWidth(box.current.clientWidth));
    watch.observe(box.current);
    return () => watch.disconnect();
  }, [box]);
  return width || 800;
}

/** The video laid out in time: its shots, and the voice, music, titles and captions over them. */
export default function Timeline() {
  const { board, change, shot, select, playback } = useWorkspace();
  const { times, time, seek } = playback;
  const [zoom, setZoom] = useState('open');
  const box = useRef(null);
  const width = useWidth(box);
  const scale = scaleOf(zoom, times.total, width);
  const fit = fitting(times.total, width);
  const at = board.shots.indexOf(shot);

  // Zooming keeps the marker where it is on screen, or the left edge when the marker is out of view.
  const before = useRef(scale);
  useLayoutEffect(() => {
    const was = before.current;
    before.current = scale;
    if (was === scale) return;
    const { scrollLeft, clientWidth } = box.current;
    const marker = time * was - scrollLeft;
    const inView = marker >= 0 && marker <= clientWidth;
    box.current.scrollLeft = inView ? time * scale - marker : (scrollLeft / was) * scale;
  }, [scale, time]);

  const add = () => {
    const next = addShot(board, shot.id);
    change(next);
    select({ kind: 'shot', shot: next.shots[at + 1].id });
  };

  // Press anywhere to go to that moment, and drag to look through the video. A dragged shot moves instead, and a
  // finger scrolls everywhere but on the ruler.
  const scrubbing = useRef(null);
  const latestSeek = useRef(seek);
  useEffect(() => {
    latestSeek.current = seek;
  });
  useEffect(() => () => scrubbing.current?.(), []);
  const press = (e) => {
    if (e.button || e.target.closest('.trim')) return;
    if (e.pointerType === 'touch' && !e.target.closest('.ruler')) return;
    const inner = e.currentTarget;
    const go = ({ clientX }) => latestSeek.current((clientX - inner.getBoundingClientRect().left) / scale);
    go(e);
    if (e.target.closest('.clip.shot')) return;
    const end = () => {
      window.removeEventListener('pointermove', go);
      window.removeEventListener('pointerup', end);
      window.removeEventListener('pointercancel', end);
      scrubbing.current = null;
    };
    scrubbing.current = end;
    window.addEventListener('pointermove', go);
    window.addEventListener('pointerup', end);
    window.addEventListener('pointercancel', end);
  };

  return (
    <section className="timeline" aria-label="Timeline">
      <div className="timeline-bar">
        <Button size="small" icon="plus" onClick={add}>
          Add shot
        </Button>
        <span className="hint">after shot {at + 1}</span>
        <span className="spacer" />
        <span className="hint drag-hint">Drag a shot to move it, or its edge to change its length</span>
        <Button size="small" kind="quiet" icon="fit" aria-pressed={scale === fit} onClick={() => setZoom('fit')}>
          Fit
        </Button>
        <label className="zoom">
          <span className="sr-only">Zoom the timeline</span>
          <Icon name="minus" />
          <input
            type="range"
            min={0}
            max={100}
            value={sliderOf(scale, fit)}
            aria-valuetext={`${Math.round(scale / fit)} times closer than the whole video`}
            onChange={(e) => setZoom(zoomAt(Number(e.target.value), fit))}
          />
          <Icon name="plus" />
        </label>
      </div>
      <div className="timeline-body">
        <div className="track-names" aria-hidden="true">
          <span />
          {TRACKS.map(([label, icon]) => (
            <span key={label}>
              <Icon name={icon} />
              {label}
            </span>
          ))}
        </div>
        <div className="tracks" ref={box}>
          <div className="tracks-inner" style={{ width: times.total * scale + ROOM }} onPointerDown={press}>
            <Ruler scale={scale} />
            {TRACKS.map(([label, , Track]) => (
              <Track key={label} scale={scale} onTrim={() => setZoom(scale)} />
            ))}
            <Playhead scale={scale} />
          </div>
        </div>
      </div>
    </section>
  );
}
