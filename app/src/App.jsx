import { lazy, Suspense, useEffect, useState } from 'react';
import HomePage from './features/home/HomePage.jsx';
import { useRoute } from './shared/route.js';
import { api } from './shared/api.js';

// Each page loads the first time it opens.
const LibraryPage = lazy(() => import('./features/library/LibraryPage.jsx'));
const ProjectPage = lazy(() => import('./features/project/ProjectPage.jsx'));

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

  useEffect(() => {
    api('/library').then(setLibrary, (e) => setError(e.message));
  }, []);

  const failed = error && <p className="notice bad">{error}</p>;
  if (page === 'video') {
    // A video is a workspace of its own, with its own top bar.
    return (
      failed ||
      (library && (
        <Suspense>
          <ProjectPage key={name} name={name} step={step} library={library} />
        </Suspense>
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
            />
          </Suspense>
        )}
        {library && !inLibrary && <HomePage library={library} />}
      </main>
    </>
  );
}
