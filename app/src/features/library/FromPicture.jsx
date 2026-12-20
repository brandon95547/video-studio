import { useState } from 'react';
import { api } from '../../shared/api.js';
import { freeName } from '../../shared/names.js';
import { useJob } from '../../shared/useJob.js';
import { Dialog } from '../../shared/ui/Dialog.jsx';
import { Button, Field, FileButton } from '../../shared/ui/controls.jsx';
import { Progress } from '../../shared/ui/Progress.jsx';
import Turntable from './Turntable.jsx';

/**
 * Makes a character from a picture: choose one, watch it being made, then turn it around and keep it or try another.
 * taken: the characters' names so far. onMade(key, character) hears the one kept; onClose ends.
 */
export default function FromPicture({ taken, onMade, onClose }) {
  const [title, setTitle] = useState('');
  const [file, setFile] = useState(null);
  const [job, setJob] = useState(null);
  const [made, setMade] = useState(null); // { key, character }
  const [error, setError] = useState('');

  useJob(job?.id, {
    update: setJob,
    end: async (now) => {
      setJob(null);
      if (now.state === 'failed') setError(now.error);
      if (now.state !== 'done') return;
      const { characters } = await api('/library');
      const key = now.project.replace(/^figure:/, '');
      setMade({ key, character: characters[key] });
    },
    fail: (e) => {
      setJob(null);
      setError(e.message);
    },
  });

  const start = async () => {
    setError('');
    const key = freeName(title, taken, 'from-a-picture');
    try {
      setJob(await api(`/figures/${key}?title=${encodeURIComponent(title.trim())}`, { method: 'POST', body: file }));
    } catch (e) {
      setError(e.message);
    }
  };
  const close = () => {
    if (job) api(`/jobs/${job.id}`, { method: 'DELETE' }).catch(() => {}); // closing stops it
    if (made) onMade(made.key, made.character); // and keeps what was made
    onClose();
  };
  const again = async () => {
    try {
      await api(`/library/characters/${made.key}`, { method: 'DELETE' });
      setMade(null);
      setFile(null);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <Dialog title="A character from a picture" onClose={close}>
      {made ? (
        <>
          <Turntable name={made.key} title={made.character.name} />
          <p className="hint">
            Built from one side, so its back is a guess. It can stand and dance in a shot; its page can let it try every
            move.
          </p>
          <div className="dialog-actions">
            <Button onClick={again}>Try another picture</Button>
            <Button kind="primary" onClick={close}>
              Keep it
            </Button>
          </div>
        </>
      ) : job ? (
        <Progress job={job} what="the character" waiting="Waiting for other work to finish…" stop="Cancel" />
      ) : (
        <>
          <Field label="Name">
            {(id) => (
              <input id={id} type="text" value={title} maxLength={40} onChange={(e) => setTitle(e.target.value)} />
            )}
          </Field>
          <div className="field">
            <span className="label">Picture</span>
            <div className="choose">
              <FileButton accept="image/png,image/jpeg,image/webp" onFile={setFile}>
                {file ? 'Choose another' : 'Choose a picture'}
              </FileButton>
              {file && <span className="muted">{file.name}</span>}
            </div>
            <p className="hint">
              Works best with one whole figure, seen from the front, arms a little away from the body. It takes about 2
              minutes, on this Mac.
            </p>
          </div>
          {error && <p className="notice bad">{error}</p>}
          <div className="dialog-actions">
            <Button onClick={close}>Cancel</Button>
            <Button kind="primary" disabled={!file || !title.trim()} onClick={start}>
              Make it
            </Button>
          </div>
        </>
      )}
      {(job || made) && error && <p className="notice bad">{error}</p>}
    </Dialog>
  );
}
