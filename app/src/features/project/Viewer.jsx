import { useState } from 'react';
import { clock } from '../../shared/names.js';
import { Icon } from '../../shared/ui/Icon.jsx';
import { addMember, lengthOf, MAX_CAST, shotName } from './board.js';
import { Still } from './stills.jsx';
import { useWorkspace } from './workspace.js';

export const CHARACTER = 'application/x-studio-character'; // what a dragged character card carries

/**
 * The picture of the shot being edited, with its words over it. A character dropped on it joins the shot.
 * Play shows the draft, when there is one.
 */
export default function Viewer() {
  const { name, board, change, draft, shot, select, heard, stills, videos } = useWorkspace();
  const { stills: pictures, drawing, error } = stills;
  const [playing, setPlaying] = useState(false);
  const [over, setOver] = useState(false);
  const at = board.shots.indexOf(shot);
  const lengths = board.shots.map((s) => lengthOf(s, heard));
  const starts = lengths.map((_, i) => lengths.slice(0, i).reduce((a, b) => a + b, 0));
  const total = starts.at(-1) + lengths.at(-1);
  const made = videos.videos?.draft;
  const go = (by) =>
    select({ kind: 'shot', shot: board.shots[(at + by + board.shots.length) % board.shots.length].id });
  const full = shot.cast.length >= MAX_CAST;

  const drop = (e) => {
    e.preventDefault();
    setOver(false);
    const who = e.dataTransfer.getData(CHARACTER);
    if (who && !full) change((b) => addMember(b, shot.id, who));
  };
  return (
    <div className="viewer">
      {/* The whole stage takes a dropped character, so the part a panel leaves showing is enough. */}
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
          {playing && made?.url ? (
            <video key={made.url} src={made.url} autoPlay controls playsInline onEnded={() => setPlaying(false)} />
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
            </>
          )}
          {over && <span className="drop-hint">Drop to put them in this shot</span>}
        </div>
        {playing && (
          <span className="chip playing">
            Playing the draft ·{' '}
            <button type="button" className="link" onClick={() => setPlaying(false)}>
              Back to editing
            </button>
          </span>
        )}
        {!playing && drawing && pictures[shot.id] && <span className="chip playing">Drawing…</span>}
      </div>
      {error && <p className="notice bad">{error}</p>}
      <div className="controls" role="toolbar" aria-label="Shots">
        <button type="button" className="btn btn-quiet btn-icon" onClick={() => go(-1)} aria-label="Previous shot">
          <Icon name="prev" />
        </button>
        <button
          type="button"
          className="btn btn-icon play"
          disabled={!made?.url}
          onClick={() => setPlaying(!playing)}
          aria-label={playing ? 'Stop the draft' : 'Play the draft'}
          title={
            made?.url
              ? made.current
                ? 'Play the draft'
                : 'Play the draft, made before your last changes'
              : 'Make a draft to play it'
          }
        >
          <Icon name={playing ? 'pause' : 'play'} solid />
        </button>
        <button type="button" className="btn btn-quiet btn-icon" onClick={() => go(1)} aria-label="Next shot">
          <Icon name="next" />
        </button>
        <span className="clock">
          <b>{clock(starts[at])}</b> / {clock(total)}
        </span>
        <span className="spacer" />
        <span className="where">
          Shot {at + 1} of {board.shots.length} · {shotName(shot, at + 1)}
        </span>
      </div>
    </div>
  );
}
