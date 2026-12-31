import { useEffect, useRef, useState } from 'react';
import { clock } from '../../shared/names.js';
import { Icon } from '../../shared/ui/Icon.jsx';
import { addMember, MAX_CAST, shotAt, shotName } from './board.js';
import { useNow } from './playback.js';
import Cast from './Cast.jsx';
import { Still } from './stills.jsx';
import { useWorkspace } from './workspace.js';
import './viewer.css';

export const CHARACTER = 'application/x-studio-character'; // what a dragged character card carries

/** Whether an element fills the screen, a way to turn that on and off, and why not when the browser refuses. */
function useFullScreen(ref) {
  const [full, setFull] = useState(false);
  const [refused, setRefused] = useState('');
  useEffect(() => {
    const look = () => setFull(document.fullscreenElement === ref.current);
    document.addEventListener('fullscreenchange', look);
    return () => document.removeEventListener('fullscreenchange', look);
  }, [ref]);
  const toggle = () => {
    setRefused('');
    const asked = full ? document.exitFullscreen() : ref.current.requestFullscreen();
    asked.catch(() => setRefused("The browser didn't allow full screen."));
  };
  return [full, toggle, refused];
}

function Clock({ playback }) {
  const now = useNow(playback, clock);
  return (
    <span className="clock">
      <b>{now}</b> / {clock(playback.times.total)}
    </span>
  );
}

function Where({ playback, shots }) {
  const at = useNow(playback, (time) => shotAt(playback.times, time));
  return (
    <span className="where">
      Shot {at + 1} of {shots.length} · {shotName(shots[at], at + 1)}
    </span>
  );
}

/**
 * The picture of the shot being edited, with its words over it. A character dropped on it joins the shot.
 * Play shows the draft from the moment the timeline is at, when there is one.
 */
export default function Viewer() {
  const { name, board, change, draft, shot, stills, videos, playback } = useWorkspace();
  const { stills: pictures, drawing, error } = stills;
  const { playing, times, seek } = playback;
  const [over, setOver] = useState(false);
  const viewer = useRef(null);
  const [fullScreen, toggleFullScreen, refused] = useFullScreen(viewer);
  const made = videos.videos?.draft;
  const full = shot.cast.length >= MAX_CAST;
  const go = (by) => {
    const at = shotAt(times, playback.now());
    seek(times.starts[(at + by + times.starts.length) % times.starts.length]);
  };

  const drop = (e) => {
    e.preventDefault();
    setOver(false);
    const who = e.dataTransfer.getData(CHARACTER);
    if (who && !full) change((b) => addMember(b, shot.id, who));
  };
  return (
    <div className="viewer" ref={viewer}>
      {/* The whole stage takes a dropped character, so it is enough to let go near the picture. */}
      <div
        className={`stage ${drawing ? 'is-waiting' : ''} ${over ? 'drop-ok' : ''}`}
        aria-busy={drawing}
        onDragOver={(e) => {
          if (!e.dataTransfer.types.includes(CHARACTER) || full) return;
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={(e) => !e.currentTarget.contains(e.relatedTarget) && setOver(false)}
        onDrop={drop}
      >
        <div className={`frame ${board.format}`}>
          {playing ? (
            <video key={made.url} src={made.url} autoPlay playsInline {...playback.player} />
          ) : (
            <>
              <Still src={pictures[shot.id]} drawing={drawing} />
              {pictures[shot.id] && (
                <img
                  className="words"
                  src={`/api/projects/${name}/shots/${shot.id}/text?v=${draft.saved}`}
                  alt={[shot.title, shot.line].filter(Boolean).join('. ')}
                />
              )}
              <Cast />
            </>
          )}
          {over && <span className="drop-hint">Drop to put them in this shot</span>}
        </div>
        {playing && (
          <span className="chip playing">
            {made.current ? 'Playing the draft' : 'Playing the draft, made before your last changes'}
          </span>
        )}
        {!playing && drawing && pictures[shot.id] && <span className="chip playing">Drawing…</span>}
      </div>
      {(error || refused) && <p className="notice bad">{error || refused}</p>}
      <div className="controls" role="toolbar" aria-label="Playback">
        <button type="button" className="btn btn-quiet btn-icon" onClick={() => go(-1)} aria-label="Previous shot">
          <Icon name="prev" />
        </button>
        <button
          type="button"
          className="btn btn-icon play"
          disabled={!made?.url}
          onClick={playback.toggle}
          aria-label={playing ? 'Stop the draft' : 'Play the draft'}
          title={made?.url ? `${playing ? 'Stop' : 'Play from here'} (Space)` : 'Make a draft to play it'}
        >
          <Icon name={playing ? 'pause' : 'play'} solid />
        </button>
        <button type="button" className="btn btn-quiet btn-icon" onClick={() => go(1)} aria-label="Next shot">
          <Icon name="next" />
        </button>
        <Clock playback={playback} />
        <span className="spacer" />
        <Where playback={playback} shots={board.shots} />
        {document.fullscreenEnabled && (
          <button
            type="button"
            className="btn btn-quiet btn-icon"
            onClick={toggleFullScreen}
            aria-label={fullScreen ? 'Leave full screen' : 'Full screen'}
            title={fullScreen ? 'Leave full screen (Escape)' : 'Full screen'}
          >
            <Icon name={fullScreen ? 'shrink' : 'expand'} />
          </button>
        )}
      </div>
    </div>
  );
}
