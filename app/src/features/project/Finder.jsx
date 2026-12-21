import { useEffect, useRef, useState } from 'react';
import { Dialog } from '../../shared/ui/Dialog.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { go } from '../../shared/route.js';
import { shotName } from './board.js';
import { TOOLS, VIDEOS, useWorkspace } from './workspace.js';

/** ⌘K: find a shot, a tool or a page by typing, and go there. It only takes you places; it changes nothing. */
export default function Finder({ onClose }) {
  const { board, select, open, place } = useWorkspace();
  const [query, setQuery] = useState('');
  const [at, setAt] = useState(0);
  const list = useRef(null);
  const show = (where) => where !== place && open(where);
  const places = [
    ...board.shots.map((s, i) => [
      `Shot ${i + 1}: ${shotName(s, i + 1)}`,
      'film',
      () => select({ kind: 'shot', shot: s.id }),
    ]),
    ...TOOLS.map(([key, label, icon]) => [`${label} panel`, icon, () => show(key)]),
    ['Videos made', 'layers', () => show(VIDEOS)],
    ['Characters page', 'users', () => go('characters')],
    ['Scenes page', 'image', () => go('scenes')],
    ['Home', 'back', () => go('')],
  ];
  const found = places.filter(([label]) => label.toLowerCase().includes(query.trim().toLowerCase()));
  const pick = (index) => {
    const chosen = found[index];
    if (!chosen) return;
    onClose();
    chosen[2]();
  };
  useEffect(() => {
    list.current?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' });
  }, [at]);
  return (
    <Dialog title="Find" onClose={onClose}>
      <input
        type="text"
        className="finder-query"
        autoFocus
        placeholder="A shot, a tool or a page"
        aria-label="Find a shot, a tool or a page"
        aria-controls="finder-list"
        aria-activedescendant={found[at] ? `finder-${at}` : undefined}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setAt(0);
        }}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') setAt(Math.min(at + 1, found.length - 1));
          else if (e.key === 'ArrowUp') setAt(Math.max(at - 1, 0));
          else if (e.key === 'Enter') pick(at);
          else return;
          e.preventDefault();
        }}
      />
      <ul id="finder-list" className="finder-list" role="listbox" ref={list} aria-label="Places">
        {found.map(([label, icon], i) => (
          <li
            key={label}
            id={`finder-${i}`}
            role="option"
            aria-selected={i === at}
            onPointerMove={() => setAt(i)}
            onClick={() => pick(i)}
          >
            <Icon name={icon} />
            {label}
          </li>
        ))}
        {!found.length && <li className="hint">Nothing by that name.</li>}
      </ul>
      <p className="hint">↑ ↓ to move, Enter to go, Escape to close.</p>
    </Dialog>
  );
}
