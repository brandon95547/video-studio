import { lazy, Suspense, useEffect, useState } from 'react';
import HomePage from './features/home/HomePage.jsx';
import MakingStatus from './features/library/MakingStatus.jsx';
import { useMaking } from './features/library/useMaking.js';
import { go, useRoute } from './shared/route.js';
import { api } from './shared/api.js';

// Each page loads the first time it opens.
const LibraryPage = lazy(() => import('./features/library/LibraryPage.jsx'));
const ProjectPage = lazy(() => import('./features/project/ProjectPage.jsx'));
const MakeCharacter = lazy(() => import('./features/library/MakeCharacter.jsx')); // only when asked for

const NAV = [
  ['', 'Videos'],
  ['characters', 'Characters'],
  ['scenes', 'Scenes'],
];

export default function App() {
  const [page, name, step] = useRoute();
  const [library, setLibrary] = useState(null);
  const [error, setError] = useState('');
  const [actions, setActions] = useState(null); // where a page puts its own buttons, in the top bar
  const [dialog, setDialog] = useState(null); // New character, when open: { fresh, design }

  useEffect(() => {
    api('/library').then(setLibrary, (e) => setError(e.message));
  }, []);

  const setCharacters = (next) => setLibrary((l) => ({ ...l, characters: next(l.characters) }));
  const making = useMaking(async (key) => {
    const { characters } = await api('/library');
    setCharacters((all) => ({ ...all, [key]: characters[key] }));
    return characters[key];
  });
  const status = !dialog && <MakingStatus making={making} onOpen={() => setDialog({ fresh: false })} />;
  const maker = dialog && library && (
    <Suspense>
      <MakeCharacter
        making={making}
        fresh={dialog.fresh}
        taken={Object.keys(library.characters)}
        onDesign={dialog.design}
        onKeep={(key) => page !== 'video' && go('characters', key)} // in a video, the work there goes on
        onDrop={(key) => setCharacters((all) => Object.fromEntries(Object.entries(all).filter(([k]) => k !== key)))}
        onClose={() => setDialog(null)}
      />
    </Suspense>
  );

  const failed = error && <p className="notice bad">{error}</p>;
  if (page === 'video') {
    // A video is a workspace of its own, with its own top bar.
    return (
      failed ||
      (library && (
        <>
          <Suspense>
            <ProjectPage key={name} name={name} step={step} library={library} status={status} />
          </Suspense>
          {maker}
        </>
      ))
    );
  }
  const inLibrary = page === 'characters' || page === 'scenes';
  return (
    <>
      <header className="appbar">
        <a className="brand" href="#/">
          <span className="brand-mark" aria-hidden="true" />
          <span className="brand-name">Video Studio</span>
        </a>
        <nav className="nav" aria-label="Main">
          {NAV.map(([path, label]) => (
            <a key={path} href={`#/${path}`} aria-current={(inLibrary ? page : '') === path ? 'page' : undefined}>
              {label}
            </a>
          ))}
        </nav>
        <span className="spacer" />
        {status}
        <div className="page-actions" ref={setActions} />
      </header>
      <main>
        {failed}
        {library && inLibrary && (
          <Suspense>
            <LibraryPage
              key={page}
              kind={page}
              name={name}
              library={library}
              setLibrary={setLibrary}
              actions={actions}
              onNew={(design) => {
                if (!making.now) making.clear();
                setDialog({ fresh: true, design });
              }}
            />
          </Suspense>
        )}
        {library && !inLibrary && <HomePage library={library} actions={actions} drawer={page === 'videos'} />}
      </main>
      {maker}
    </>
  );
}
