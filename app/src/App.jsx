import { useEffect, useState } from 'react';
import HomePage from './features/home/HomePage.jsx';
import LibraryPage from './features/library/LibraryPage.jsx';
import ProjectPage from './features/project/ProjectPage.jsx';
import { useRoute } from './shared/route.js';
import { api } from './shared/api.js';

const NAV = [
  ['', 'Videos'],
  ['characters', 'Characters'],
  ['scenes', 'Scenes'],
];

export default function App() {
  const [page, name, step] = useRoute();
  const [library, setLibrary] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/library').then(setLibrary, (e) => setError(e.message));
  }, []);

  const inLibrary = page === 'characters' || page === 'scenes';
  return (
    <>
      <header className="bar">
        <a className="brand" href="#/">
          <span className="brand-mark" aria-hidden="true" />
          Video Studio
        </a>
        <nav className="nav" aria-label="Main">
          {NAV.map(([path, label]) => (
            <a key={path} href={`#/${path}`} aria-current={(inLibrary ? page : '') === path ? 'page' : undefined}>
              {label}
            </a>
          ))}
        </nav>
      </header>
      <main>
        {error && <p className="notice bad">{error}</p>}
        {library && inLibrary && (
          <LibraryPage key={page} kind={page} name={name} library={library} setLibrary={setLibrary} />
        )}
        {library && page === 'video' && <ProjectPage key={name} name={name} step={step} library={library} />}
        {library && !inLibrary && page !== 'video' && <HomePage templates={library.templates} />}
      </main>
    </>
  );
}
