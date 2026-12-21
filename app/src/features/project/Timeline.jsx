import { useState } from 'react';
import { Button } from '../../shared/ui/controls.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { addShot, lengthOf, moveShot, placeShot, recordingOf, shotName, textOf } from './board.js';
import { useWorkspace } from './workspace.js';

const SHOT = 'application/x-studio-shot'; // what a dragged shot carries
const PER_SECOND = 48; // pixels a second, at the smallest zoom
const CAPTIONS = { highlight: 'Follow the words', word: 'One word at a time', box: 'Plain box' };
const TRACKS = [
  ['Shots', 'film'],
  ['Voice', 'mic'],
  ['Music', 'music'],
  ['Titles', 'type'],
  ['Captions', 'caption'],
];

/** One clip on a track. Selecting it shows it in the inspector. */
function Clip({ kind, left, width, chosen, label, onSelect, children, ...rest }) {
  return (
    <button
      type="button"
      className={`clip ${kind} ${chosen ? 'chosen' : ''}`}
      style={{ left, width }}
      aria-pressed={chosen}
      aria-label={label}
      onClick={onSelect}
      {...rest}
    >
      {children}
    </button>
  );
}

/** The video laid out in time: its shots, and the voice, music, titles and captions over them. */
export default function Timeline() {
  const { board, change, sel, shot, select, heard, stills, library } = useWorkspace();
  const [zoom, setZoom] = useState(1);
  const [dropAt, setDropAt] = useState(null);
  const scale = PER_SECOND * zoom;
  const lengths = board.shots.map((s) => lengthOf(s, heard));
  const starts = lengths.map((_, i) => lengths.slice(0, i).reduce((a, b) => a + b, 0));
  const total = starts.at(-1) + lengths.at(-1);
  const at = board.shots.indexOf(shot);
  const span = (i) => ({ left: starts[i] * scale, width: lengths[i] * scale });
  const is = (kind, id = shot.id) => sel.kind === kind && sel.shot === id;
  const text = textOf(board);
  const every = zoom < 1.5 ? 2 : 1; // seconds between the ruler's numbers

  const add = () => {
    const next = addShot(board, shot.id);
    change(next);
    select({ kind: 'shot', shot: next.shots[at + 1].id });
  };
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
  const performers = (s) =>
    s.cast
      .filter((m) => m.performance)
      .map((m) => library.characters[m.character]?.name ?? m.character)
      .join(', ');

  return (
    <section className="timeline" aria-label="Timeline">
      <div className="timeline-bar">
        <Button size="small" icon="plus" onClick={add}>
          Add shot
        </Button>
        <span className="hint">after shot {at + 1}</span>
        <span className="spacer" />
        <span className="hint drag-hint">Drag a shot to move it</span>
        <label className="zoom">
          <span className="sr-only">Zoom the timeline</span>
          <Icon name="minus" />
          <input
            type="range"
            min={1}
            max={3}
            step={0.1}
            value={zoom}
            onChange={(e) => setZoom(Number(e.target.value))}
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
        <div className="tracks">
          <div className="tracks-inner" style={{ width: total * scale + 24 }}>
            <div className="track ruler" aria-hidden="true">
              {Array.from({ length: Math.floor(total) + 1 }, (_, s) => (
                <span key={s} className={`tick ${s % every ? '' : 'big'}`} style={{ left: s * scale }}>
                  {s % every ? '' : `0:${String(s).padStart(2, '0')}`}
                </span>
              ))}
            </div>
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
              {board.shots.map((s, i) => (
                <Clip
                  key={s.id}
                  kind="shot"
                  {...span(i)}
                  chosen={is('shot', s.id) || (sel.kind === 'member' && sel.shot === s.id)}
                  label={`Shot ${i + 1}: ${shotName(s, i + 1)} (Alt and an arrow key move it)`}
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
                  onSelect={() => select({ kind: 'shot', shot: s.id })}
                >
                  {stills.stills[s.id] && <img src={stills.stills[s.id]} alt="" className={board.format} />}
                  <span className="clip-words">
                    <strong>
                      {i + 1} · {shotName(s, i + 1)}
                    </strong>
                    <span>{lengths[i].toFixed(1)} s</span>
                  </span>
                </Clip>
              ))}
              {dropAt !== null && (
                <span className="drop-line" style={{ left: (starts[dropAt] ?? total) * scale - 2 }} />
              )}
            </div>
            <div className="track">
              {board.shots.map(
                (s, i) =>
                  s.audio && (
                    <Clip
                      key={s.id}
                      kind="voice"
                      {...span(i)}
                      chosen={is('voice', s.id)}
                      label={`Recording in shot ${i + 1}`}
                      onSelect={() => select({ kind: 'voice', shot: s.id })}
                    >
                      <span className="clip-label">
                        {recordingOf(s) === 'sound' ? 'Voice' : 'Your face'}
                        {performers(s) && ` · ${performers(s)}`}
                      </span>
                    </Clip>
                  ),
              )}
            </div>
            <div className="track">
              {board.music && (
                <Clip
                  kind="music"
                  left={0}
                  width={total * scale}
                  chosen={sel.kind === 'music'}
                  label="Background music"
                  onSelect={() => select({ kind: 'music', shot: shot.id })}
                >
                  <span className="clip-label">{board.music.name || board.music.file}</span>
                </Clip>
              )}
            </div>
            <div className="track short">
              {board.shots.map(
                (s, i) =>
                  s.title?.trim() && (
                    <Clip
                      key={s.id}
                      kind="title"
                      {...span(i)}
                      chosen={is('title', s.id)}
                      label={`Title in shot ${i + 1}`}
                      onSelect={() => select({ kind: 'title', shot: s.id })}
                    >
                      <span className="clip-label">{s.title}</span>
                    </Clip>
                  ),
              )}
            </div>
            <div className="track short">
              <Clip
                kind={`caption ${text.captions === 'none' ? 'ghost' : ''}`}
                left={0}
                width={total * scale}
                chosen={sel.kind === 'captions'}
                label="Captions"
                onSelect={() => select({ kind: 'captions', shot: shot.id })}
              >
                <span className="clip-label">
                  {text.captions === 'none' ? 'No captions' : `Captions · ${CAPTIONS[text.captions]}`}
                </span>
              </Clip>
            </div>
            <span className="playhead" style={{ left: starts[at] * scale }} aria-hidden="true" />
          </div>
        </div>
      </div>
    </section>
  );
}
