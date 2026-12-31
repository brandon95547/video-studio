import { useState } from 'react';
import { api } from '../../shared/api.js';
import { words } from '../../shared/names.js';
import { go } from '../../shared/route.js';
import { Button, Field } from '../../shared/ui/controls.jsx';
import { Dialog } from '../../shared/ui/Dialog.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { SHAPES, shots } from './shapes.js';

const EMPTY = 'blank'; // the start with nothing in it
/** The starts with the most shots first, and the empty one last. */
const inOrder = (templates) =>
  Object.entries(templates).sort(
    ([a, one], [b, other]) => (a === EMPTY) - (b === EMPTY) || other.shots.length - one.shots.length,
  );

function NewVideo({ template, about, onClose }) {
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const create = async (event) => {
    event.preventDefault();
    try {
      const made = await api('/projects', { method: 'POST', json: { title, template, format: about.format } });
      go('video', made.name);
    } catch (e) {
      setError(e.message);
    }
  };
  return (
    <Dialog title="New video" onClose={onClose}>
      <form onSubmit={create}>
        <p className="muted">
          Starts from {words(template)}. {about.about}.
        </p>
        <Field label="Title">
          {(id) => (
            <input
              id={id}
              type="text"
              required
              maxLength={80}
              placeholder="My first video"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          )}
        </Field>
        <p className="hint">It opens {SHAPES[about.format]}. Change the shape any time at the top of the video.</p>
        {error && <p className="notice bad">{error}</p>}
        <div className="dialog-actions">
          <Button onClick={onClose}>Cancel</Button>
          <Button kind="primary" type="submit">
            Create video
          </Button>
        </div>
      </form>
    </Dialog>
  );
}

/** The ways to start a video, in one slim row. */
export default function Starts({ templates }) {
  const [starting, setStarting] = useState(null);
  return (
    <section aria-labelledby="home-start">
      <h2 id="home-start" className="starts-head">
        Start a video
      </h2>
      <ul className="starts">
        {inOrder(templates).map(([key, template]) => (
          <li key={key}>
            <button type="button" className="start" onClick={() => setStarting(key)}>
              <span className="start-art" aria-hidden="true">
                <Icon name={key === EMPTY ? 'plus' : 'film'} />
              </span>
              <span>
                <strong>{words(key)}</strong>
                <span className="meta">
                  {shots(template.shots.length)} · {SHAPES[template.format]}
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
      {starting && <NewVideo template={starting} about={templates[starting]} onClose={() => setStarting(null)} />}
    </section>
  );
}
