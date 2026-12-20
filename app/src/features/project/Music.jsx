import { useState } from 'react';
import { api } from '../../shared/api.js';
import { Button, Choices, FileButton, Slider } from '../../shared/ui/controls.jsx';
import { editMusic, removeMusic } from './board.js';

const clock = (seconds) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

/** The song under the whole video. */
export default function Music({ name, board, change }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [length, setLength] = useState(0);
  const { music } = board;

  const add = async (file) => {
    setBusy(true);
    setError('');
    try {
      const made = await api(`/projects/${name}/music`, { method: 'POST', body: file });
      change((b) => editMusic(b, { file: made.audio, name: file.name.replace(/\.[^.]+$/, ''), start: 0 }));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel" aria-labelledby="music">
      <h2 id="music">Background music</h2>
      {music ? (
        <p className="read-line">{music.name || music.file}</p>
      ) : (
        <p className="muted">
          One song under the whole video. It starts over if it is short, and fades out at the end.
        </p>
      )}
      {music && (
        <audio
          controls
          preload="metadata"
          src={`/media/${name}/audio/${music.file}`}
          onLoadedMetadata={(e) => setLength(e.target.duration)}
        />
      )}
      <div className="tools">
        <FileButton accept="audio/*,video/*" disabled={busy} onFile={add}>
          {music ? 'Use another song' : 'Add a song'}
        </FileButton>
        {music && (
          <Button kind="quiet" disabled={busy} onClick={() => change(removeMusic)}>
            Remove
          </Button>
        )}
      </div>
      {busy && <p role="status">Saving the song…</p>}
      {error && <p className="notice bad">{error}</p>}
      {music && (
        <>
          <Slider
            label="Volume, next to the voice"
            min={0.05}
            max={1}
            value={music.volume}
            show={(v) => `${Math.round(v * 100)}%`}
            onChange={(volume) => change((b) => editMusic(b, { volume }))}
          />
          <Slider
            label="Start the song at"
            min={0}
            max={Math.max(music.start, Math.floor(length) - 1, 1)}
            step={1}
            value={music.start}
            show={clock}
            onChange={(start) => change((b) => editMusic(b, { start }))}
          />
          <Choices
            label="While someone speaks"
            value={music.duck ? 'duck' : 'same'}
            options={[
              ['duck', 'Turn it down'],
              ['same', 'Leave it'],
            ]}
            onChange={(choice) => change((b) => editMusic(b, { duck: choice === 'duck' }))}
          />
        </>
      )}
    </section>
  );
}
