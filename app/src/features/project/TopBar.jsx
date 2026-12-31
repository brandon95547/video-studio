import { Choices, SaveState } from '../../shared/ui/controls.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { Menu } from '../../shared/ui/Menu.jsx';
import { VIDEOS, useWorkspace } from './workspace.js';

const SHAPES = [
  ['vertical', 'Vertical'],
  ['wide', 'Wide'],
  ['square', 'Square'],
];

/** Undo or Redo, naming what it will undo or redo. what: nothing when there is nothing to. */
function Step({ does, what, icon, keys, onClick }) {
  const label = what ? `${does} ${what}` : `Nothing to ${does.toLowerCase()}`;
  return (
    <button
      type="button"
      className="btn btn-quiet btn-icon"
      disabled={!what}
      onClick={onClick}
      aria-label={label}
      aria-keyshortcuts={keys === '⌘Z' ? 'Meta+Z' : 'Shift+Meta+Z'}
      title={what ? `${label}  ${keys}` : label}
    >
      <Icon name={icon} />
    </button>
  );
}

/** The video's top bar: its title and shape, finding things, and making the video. status: the app's own news. */
export default function TopBar({ onFind, status }) {
  const { board, change, history, draft, open, videos } = useWorkspace();
  const { job, make } = videos;
  const start = (quality) => {
    make(quality);
    open(VIDEOS);
  };
  return (
    <header className="appbar">
      <a className="btn btn-quiet btn-icon" href="#/" aria-label="Home" title="Home">
        <Icon name="back" />
      </a>
      <span className="sep" aria-hidden="true" />
      <label className="sr-only" htmlFor="video-title">
        Title
      </label>
      <input
        id="video-title"
        className="title-input"
        type="text"
        maxLength={80}
        value={board.title}
        onChange={(e) => change((b) => ({ ...b, title: e.target.value }))}
      />
      <SaveState {...draft} />
      <Step does="Undo" what={history.undo} icon="undo" keys="⌘Z" onClick={() => history.go('past')} />
      <Step does="Redo" what={history.redo} icon="redo" keys="⇧⌘Z" onClick={() => history.go('future')} />
      <span className="spacer" />
      {status}
      <div className="shape">
        <Choices
          label="Shape"
          value={board.format}
          options={SHAPES}
          onChange={(format) => change((b) => ({ ...b, format }))}
        />
      </div>
      <span className="sep" aria-hidden="true" />
      <button type="button" className="btn btn-quiet btn-icon" onClick={onFind} aria-label="Find (⌘K)" title="Find  ⌘K">
        <Icon name="search" />
      </button>
      <span className="badge-anchor">
        <button
          type="button"
          className="btn btn-quiet btn-icon"
          onClick={() => open(VIDEOS)}
          aria-label={job ? 'Videos made, one being made now' : 'Videos made'}
          title="Videos made"
        >
          <Icon name="layers" />
        </button>
        {job && <span className="badge" aria-hidden="true" />}
      </span>
      <span className="split">
        <button type="button" className="btn btn-primary" disabled={Boolean(job)} onClick={() => start('draft')}>
          <Icon name="film" />
          {job ? 'Making…' : 'Make draft'}
        </button>
        <Menu
          label="More ways to make the video"
          className="btn btn-primary btn-icon"
          align="right"
          items={[
            {
              label: 'Make final',
              icon: 'sparkle',
              about: 'Full size and full quality, ready to post. Make it once the draft looks right.',
              run: () => start('final'),
            },
          ]}
        >
          <Icon name="down" />
        </Menu>
      </span>
    </header>
  );
}
