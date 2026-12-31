import { useRef, useState } from 'react';
import { Button } from '../../shared/ui/controls.jsx';
import { Confirm } from '../../shared/ui/Dialog.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import VideoCard from './VideoCard.jsx';
import { found, ORDERS, status } from './shelf.js';
import { useShelf } from './useShelf.js';

const SHOWN = 8; // videos shown before "Show all"

function Search({ value, onChange, input }) {
  return (
    <div className="search">
      <Icon name="search" />
      <input
        ref={input}
        type="text"
        role="searchbox"
        aria-label="Search videos"
        placeholder="Search videos…"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key !== 'Escape' || !value) return;
          e.stopPropagation();
          onChange('');
        }}
      />
      {value && (
        <button
          type="button"
          className="btn btn-quiet btn-icon btn-small"
          aria-label="Clear"
          onClick={() => {
            onChange('');
            input.current.focus();
          }}
        >
          <Icon name="close" />
        </button>
      )}
    </div>
  );
}

/** The videos, the last edited first, with a search and an order once there are several. */
export default function Recent({ renders }) {
  const { projects, standings, error, copied, copy, remove } = useShelf(renders.ended);
  const [search, setSearch] = useState('');
  const [order, setOrder] = useState('edited');
  const [all, setAll] = useState(false);
  const [confirm, setConfirm] = useState(null);

  const input = useRef(null);

  const askToDelete = (project) =>
    setConfirm({
      title: `Delete “${project.title}”?`,
      text: 'The video, its recordings and its storyboard move to the Trash on this Mac.',
      label: 'Move to Trash',
      run: () => remove(project),
    });
  const searching = search.trim() !== '';
  const matching = projects && found(projects, search, order);
  const shown = all || searching ? matching : matching?.slice(0, SHOWN);

  return (
    <section aria-labelledby="home-recent">
      <div className="section-head">
        <h2 id="home-recent">Recent videos</h2>
        {projects?.length > 1 && (
          <div className="shelf-tools">
            <Search value={search} onChange={setSearch} input={input} />
            <select aria-label="Sort videos" value={order} onChange={(e) => setOrder(e.target.value)}>
              {ORDERS.map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>
      {error && <p className="notice bad">{error}</p>}
      <p className="sr-only" role="status">
        {searching ? `${matching?.length ?? 0} found` : copied}
      </p>
      {projects?.length === 0 && (
        <div className="empty">
          <Icon name="film" large />
          <h3>No videos yet</h3>
          <p>Choose a start above. Talking host is the quickest way to see a character speak your words.</p>
        </div>
      )}
      {searching && matching?.length === 0 && (
        <div className="empty">
          <Icon name="search" large />
          <h3>No video is called “{search.trim()}”</h3>
          <Button
            onClick={() => {
              setSearch('');
              input.current.focus();
            }}
          >
            Clear the search
          </Button>
        </div>
      )}
      <ul className="videos">
        {shown?.map((project) => (
          <VideoCard
            key={project.name}
            project={project}
            stands={status(standings[project.name], renders.jobs, project.name)}
            onCopy={copy}
            onDelete={askToDelete}
          />
        ))}
      </ul>
      {!searching && projects?.length > SHOWN && (
        <div className="show-all">
          <Button onClick={() => setAll(!all)}>{all ? 'Show fewer' : `Show all ${projects.length}`}</Button>
        </div>
      )}
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </section>
  );
}
