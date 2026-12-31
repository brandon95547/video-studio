import { lazy, Suspense, useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { swap } from '../../shared/route.js';
import { useSaved } from '../../shared/useSaved.js';
import Inspector from './Inspector.jsx';
import Rail from './Rail.jsx';
import Slideout from './Slideout.jsx';
import TopBar from './TopBar.jsx';
import Viewer from './Viewer.jsx';
import { usePlayback } from './playback.js';
import { useStills } from './stills.jsx';
import Timeline from './timeline/Timeline.jsx';
import { useVideos } from './videos.js';
import { placeOf, TOOLS, VIDEOS, Workspace } from './workspace.js';
import './workspace.css';

// Off the first screen: loaded the first time they open.
const VideosDrawer = lazy(() => import('./VideosDrawer.jsx'));
const Finder = lazy(() => import('./Finder.jsx'));

const PRESSED = ['range', 'checkbox', 'radio', 'color', 'file', 'button']; // inputs that take no typing
const typing = (target) => {
  const field = target.closest('input, textarea, select, [contenteditable]');
  return field && !PRESSED.includes(field.type);
};
/** A control reached from the keyboard, which Space presses. On the timeline's clips Space plays; Enter selects. */
const pressing = (target) => target.matches('button:not(.clip), a, input, summary') && target.matches(':focus-visible');

/** What is selected, made whole again when the storyboard changes under it (a shot deleted, a cast member taken out). */
function settle(sel, board) {
  const shot = board.shots.find((s) => s.id === sel.shot) ?? board.shots[0];
  if (shot.id !== sel.shot) return { kind: 'shot', shot: shot.id };
  if (sel.kind === 'member' && !shot.cast[sel.index]) return { kind: 'shot', shot: shot.id };
  if (sel.kind === 'voice' && !shot.audio) return { kind: 'shot', shot: shot.id };
  if (sel.kind === 'music' && !board.music) return { kind: 'shot', shot: shot.id };
  return sel;
}

function Project({ name, step, first, library, status }) {
  const draft = useSaved(first.storyboard, (value) => api(`/projects/${name}`, { method: 'PUT', json: value }));
  const board = draft.value;
  const [heard, setHeard] = useState(first.heard ?? {});
  const stills = useStills(name, first.stills, draft);
  const videos = useVideos(name, draft);
  const [chosen, setSel] = useState({ kind: 'shot', shot: board.shots[0].id });
  const [finding, setFinding] = useState(false);
  const sel = settle(chosen, board);
  const shot = board.shots.find((s) => s.id === sel.shot);
  const playback = usePlayback({ board, heard, sel, setSel, made: videos.videos?.draft });

  const place = placeOf(step);
  const panel = TOOLS.some(([key]) => key === place) ? place : '';
  const open = (where) => swap('video', name, where === place ? '' : where);
  const close = () => swap('video', name);

  useEffect(() => {
    const key = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setFinding(true);
        return;
      }
      if (e.metaKey || e.ctrlKey || e.altKey || typing(e.target)) return;
      const asking = document.querySelector('dialog[open]');
      if (e.key === ' ') {
        if (asking || pressing(e.target)) return;
        e.preventDefault();
        if (!e.repeat) playback.toggle();
        return;
      }
      const tool = TOOLS[Number(e.key) - 1];
      if (tool) open(tool[0]);
      else if (e.key === 'Escape' && place && !asking) close();
    };
    document.addEventListener('keydown', key);
    return () => document.removeEventListener('keydown', key);
  });

  const shared = {
    name,
    board,
    change: draft.change,
    draft,
    library,
    sel,
    shot,
    select: playback.select,
    playback,
    open,
    place,
    heard,
    hear: (file, seconds) => setHeard((was) => ({ ...was, [file]: seconds })),
    stills,
    videos,
  };
  return (
    <Workspace value={shared}>
      <div className="workspace">
        <TopBar onFind={() => setFinding(true)} status={status} />
        <div className="ws">
          <Rail panel={panel} />
          <div className="center">
            <Slideout panel={panel} onClose={close} />
            <Viewer />
            <Timeline />
          </div>
          <div className="right">
            <Inspector />
            {place === VIDEOS && (
              <Suspense>
                <VideosDrawer onClose={close} />
              </Suspense>
            )}
          </div>
        </div>
      </div>
      {finding && (
        <Suspense>
          <Finder onClose={() => setFinding(false)} />
        </Suspense>
      )}
    </Workspace>
  );
}

export default function ProjectPage({ name, step, library, status }) {
  const [first, setFirst] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    api(`/projects/${name}`).then(setFirst, (e) => setError(e.message));
  }, [name]);
  if (error) return <p className="notice bad">{error}</p>;
  return first && <Project name={name} step={step} first={first} library={library} status={status} />;
}
