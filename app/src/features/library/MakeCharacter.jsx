import { useState } from 'react';
import { api } from '../../shared/api.js';
import { freeName } from '../../shared/names.js';
import { useJob } from '../../shared/useJob.js';
import { Dialog } from '../../shared/ui/Dialog.jsx';
import { Button, Field, FileButton } from '../../shared/ui/controls.jsx';
import { Progress } from '../../shared/ui/Progress.jsx';
import Turntable from './Turntable.jsx';

// What a character can be made from, and what the dialog says about each.
const SOURCES = {
  picture: {
    title: 'A character from a picture',
    label: 'Picture',
    accept: 'image/png,image/jpeg,image/webp',
    choose: 'Choose a picture',
    route: 'figures',
    fallback: 'from-a-picture',
    tip: 'Works best with one whole figure, seen from the front, arms a little away from the body. It takes about 2 minutes, on this Mac.',
    made: 'Built from one side, so its back is a guess. It can stand and dance in a shot; its page can let it try every move.',
    again: 'Try another picture',
  },
  video: {
    title: 'Create an avatar',
    label: 'Video',
    accept: 'video/quicktime,video/mp4',
    choose: 'Choose a video',
    route: 'scans',
    fallback: 'from-a-video',
    tip: 'Film your head close up for about 15 seconds, turning slowly all the way round, in soft, even light. It takes about 2 minutes, on this Mac.',
    made: 'Your head is scanned and put on a body with a skeleton, so it walks, punches and waves like a person.',
    again: 'Try another video',
  },
};

// The ways to make a character, as New character offers them: an avatar, a picture, or one designed here.
const WAYS = [
  [
    'video',
    'Create an avatar',
    'You, as a character: film your head turning, and it’s scanned onto a body that moves.',
  ],
  ['picture', 'From a picture', 'Any character from one picture, such as an illustration or a creature you found.'],
  ['design', 'Design one', 'A character drawn in the studio’s own style: pick its shape, hair and colors.'],
];

/**
 * New character: pick a way, then for an avatar or a picture, choose the file, watch it being made, and turn it
 * around to keep it or try another. taken: the characters' names so far. onMade(key, character) hears the one
 * kept; onDesign starts one designed in the studio; onClose ends.
 */
export default function MakeCharacter({ taken, onMade, onDesign, onClose }) {
  const [source, setSource] = useState(null); // 'video' or 'picture', once picked
  const from = SOURCES[source] ?? {};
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
    const key = freeName(title, taken, from.fallback);
    try {
      setJob(
        await api(`/${from.route}/${key}?title=${encodeURIComponent(title.trim())}`, { method: 'POST', body: file }),
      );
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

  if (!source) {
    return (
      <Dialog title="New character" onClose={close}>
        <div className="ways">
          {WAYS.map(([way, label, about]) => (
            <button
              key={way}
              type="button"
              className="way"
              onClick={() => (way === 'design' ? (onDesign(), onClose()) : setSource(way))}
            >
              <span className="way-label">{label}</span>
              <span className="hint">{about}</span>
            </button>
          ))}
        </div>
        <div className="dialog-actions">
          <Button onClick={close}>Cancel</Button>
        </div>
      </Dialog>
    );
  }
  return (
    <Dialog title={from.title} onClose={close}>
      {made ? (
        <>
          <Turntable name={made.key} title={made.character.name} />
          <p className="hint">{from.made}</p>
          <div className="dialog-actions">
            <Button onClick={again}>{from.again}</Button>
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
            <span className="label">{from.label}</span>
            <div className="choose">
              <FileButton accept={from.accept} onFile={setFile}>
                {file ? 'Choose another' : from.choose}
              </FileButton>
              {file && <span className="muted">{file.name}</span>}
            </div>
            <p className="hint">{from.tip}</p>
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
