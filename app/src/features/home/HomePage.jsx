import { useCallback, useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { go } from '../../shared/route.js';
import { ago, clock, words } from '../../shared/names.js';
import { libraryPicture } from '../../shared/pictures.js';
import { Button, Field } from '../../shared/ui/controls.jsx';
import { Confirm, Dialog } from '../../shared/ui/Dialog.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { Menu } from '../../shared/ui/Menu.jsx';
import './home.css';

const SHAPES = { vertical: 'Vertical', wide: 'Wide', square: 'Square' };
const SHOWN = 8; // recent videos shown before "Show all"
const shots = (n) => `${n} ${n === 1 ? 'shot' : 'shots'}`;
const EMPTY = 'blank'; // the start with nothing in it
/** The starts with the most shots first, and the empty one last. */
const starts = (templates) =>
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
        <p className="muted">Starts from {words(template)}.</p>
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

/** A small drawing of a template's shots; a dashed one for the empty start. */
function StartArt({ name, template }) {
  if (name === EMPTY) {
    return (
      <span className="start-art blank" aria-hidden="true">
        <i>
          <Icon name="plus" />
        </i>
      </span>
    );
  }
  return (
    <span className="start-art" aria-hidden="true">
      {template.shots.slice(0, 3).map((s, i) => (
        <i key={s.id} className={i === 0 ? 'on' : ''} />
      ))}
    </span>
  );
}

function VideoCard({ project, onDelete }) {
  return (
    <li className="video-card">
      <a href={`#/video/${project.name}`}>
        <span className={`video-thumb ${project.format}`}>
          {project.picture ? (
            <>
              <img className="blur" src={project.picture} alt="" loading="lazy" />
              <img className="still" src={project.picture} alt="" loading="lazy" />
            </>
          ) : (
            <span className="none">
              <Icon name="image" />
              No pictures yet
            </span>
          )}
          <span className="chip shape">{SHAPES[project.format]}</span>
          <span className="chip length">{clock(project.seconds)}</span>
        </span>
        <span className="video-info">
          <strong>{project.title}</strong>
          <span>
            {shots(project.shots)} · Edited {ago(project.changed)}
          </span>
        </span>
      </a>
      <Menu
        label={`More for ${project.title}`}
        className="btn btn-quiet btn-icon btn-small more"
        align="right"
        items={[
          { label: 'Open', icon: 'pencil', run: () => go('video', project.name) },
          { label: 'Move to Trash…', icon: 'trash', danger: true, run: () => onDelete(project) },
        ]}
      >
        <Icon name="more" />
      </Menu>
    </li>
  );
}

function LibraryRow({ kind, title, about, items }) {
  return (
    <section aria-labelledby={`home-${kind}`}>
      <div className="section-head">
        <div>
          <h2 id={`home-${kind}`}>{title}</h2>
          <p>{about}</p>
        </div>
        <a className="btn btn-quiet btn-small" href={`#/${kind}`}>
          Open {title}
        </a>
      </div>
      <ul className={`shelf-cards ${kind}`}>
        {Object.entries(items).map(([name, item]) => (
          <li key={name}>
            <a className="shelf-card" href={`#/${kind}/${name}`}>
              <img src={libraryPicture(kind, name, item)} alt="" width="240" height="300" loading="lazy" />
              <span>{item.name ?? words(name)}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function HomePage({ library }) {
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState('');
  const [starting, setStarting] = useState(null);
  const [all, setAll] = useState(false);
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
  const shown = all ? projects : projects?.slice(0, SHOWN);

  return (
    <div className="home">
      <section aria-labelledby="home-start">
        <div className="section-head">
          <div>
            <h2 id="home-start">Start a video</h2>
            <p>Pick a start, give it a title, and write your first shot.</p>
          </div>
        </div>
        <ul className="starts">
          {starts(library.templates).map(([key, template]) => (
            <li key={key}>
              <button type="button" className="start" onClick={() => setStarting(key)}>
                <StartArt name={key} template={template} />
                <span>
                  <strong>{words(key)}</strong>
                  <span className="about">{template.about}</span>
                  <span className="meta">
                    {shots(template.shots.length)} · {SHAPES[template.format]}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="home-recent">
        <div className="section-head">
          <div>
            <h2 id="home-recent">Recent videos</h2>
          </div>
          {projects?.length > SHOWN && (
            <Button kind="quiet" size="small" onClick={() => setAll(!all)}>
              {all ? 'Show fewer' : `Show all ${projects.length}`}
            </Button>
          )}
        </div>
        {error && <p className="notice bad">{error}</p>}
        {projects?.length === 0 && (
          <div className="empty">
            <Icon name="film" large />
            <h3>No videos yet</h3>
            <p>Choose a start above. Talking host is the quickest way to see a character speak your words.</p>
          </div>
        )}
        <ul className="videos">
          {shown?.map((project) => (
            <VideoCard key={project.name} project={project} onDelete={remove} />
          ))}
        </ul>
      </section>

      <div className="library-rows">
        <LibraryRow
          kind="characters"
          title="Characters"
          about="Designed once, used in any video."
          items={library.characters}
        />
        <LibraryRow kind="scenes" title="Scenes" about="Backdrops, lights and props." items={library.scenes} />
      </div>

      {starting && (
        <NewVideo template={starting} about={library.templates[starting]} onClose={() => setStarting(null)} />
      )}
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </div>
  );
}
