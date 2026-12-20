import { useCallback, useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { go } from '../../shared/route.js';
import { words } from '../../shared/names.js';
import { Button, Choices, Field } from '../../shared/ui/controls.jsx';
import { Confirm, Dialog } from '../../shared/ui/Dialog.jsx';

const SHAPES = [
  ['vertical', 'Vertical (TikTok, Reels, Shorts)'],
  ['wide', 'Wide (YouTube)'],
  ['square', 'Square'],
];

function NewVideo({ templates, onClose }) {
  const [title, setTitle] = useState('');
  const [template, setTemplate] = useState('talking-host');
  const [format, setFormat] = useState('vertical');
  const [error, setError] = useState('');
  const create = async (event) => {
    event.preventDefault();
    try {
      const made = await api('/projects', { method: 'POST', json: { title, template, format } });
      go('video', made.name, 'script');
    } catch (e) {
      setError(e.message);
    }
  };
  return (
    <Dialog title="New video" onClose={onClose}>
      <form onSubmit={create}>
        <Field label="Title">
          {(id) => (
            <input
              id={id}
              type="text"
              required
              maxLength={80}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          )}
        </Field>
        <fieldset className="templates">
          <legend>Start from</legend>
          {Object.entries(templates).map(([key, { about }]) => (
            <label key={key} className="template">
              <input type="radio" name="template" checked={template === key} onChange={() => setTemplate(key)} />
              <span>
                <strong>{words(key)}</strong>
                {about}
              </span>
            </label>
          ))}
        </fieldset>
        <Choices label="Shape" value={format} options={SHAPES} onChange={setFormat} />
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

export default function HomePage({ templates }) {
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState('');
  const [making, setMaking] = useState(false);
  const [confirm, setConfirm] = useState(null);
  const load = useCallback(() => api('/projects').then(setProjects, (e) => setError(e.message)), []);
  useEffect(() => {
    load();
  }, [load]);

  const remove = (project) =>
    setConfirm({
      title: `Delete “${project.title}”?`,
      text: 'The video, its recordings and its storyboard move to the Trash on this Mac.',
      label: 'Move to Trash',
      run: () => api(`/projects/${project.name}`, { method: 'DELETE' }).then(load),
    });

  return (
    <div className="page">
      <div className="page-head">
        <h1>Videos</h1>
        <Button kind="primary" onClick={() => setMaking(true)}>
          New video
        </Button>
      </div>
      {error && <p className="notice bad">{error}</p>}
      {projects?.length === 0 && (
        <p className="empty">No videos yet. Choose New video, pick a template, and write your first shot.</p>
      )}
      <ul className="tiles">
        {projects?.map((project) => (
          <li key={project.name} className="tile">
            <a href={`#/video/${project.name}/script`}>
              <span className="tile-picture">
                {project.picture ? <img src={project.picture} alt="" /> : <span>No pictures yet</span>}
              </span>
              <strong>{project.title}</strong>
              <span className="muted">
                {project.shots} {project.shots === 1 ? 'shot' : 'shots'}
              </span>
            </a>
            <Button kind="quiet" onClick={() => remove(project)} aria-label={`Delete ${project.title}`}>
              Delete
            </Button>
          </li>
        ))}
      </ul>
      {making && <NewVideo templates={templates} onClose={() => setMaking(false)} />}
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </div>
  );
}
