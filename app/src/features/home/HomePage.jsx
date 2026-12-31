import { lazy, Suspense } from 'react';
import { createPortal } from 'react-dom';
import { words } from '../../shared/names.js';
import { libraryPicture } from '../../shared/pictures.js';
import RendersButton from '../../shared/renders/RendersButton.jsx';
import { useRenders } from '../../shared/renders/useRenders.js';
import { swap } from '../../shared/route.js';
import Recent from './Recent.jsx';
import Starts from './Starts.jsx';
import './home.css';

const RenderDrawer = lazy(() => import('../../shared/renders/RenderDrawer.jsx')); // the first time it opens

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
              <img src={libraryPicture(kind, name)} alt="" width="240" height="300" loading="lazy" />
              <span>{item.name ?? words(name)}</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Home. actions: the top bar's place for the page's own button. drawer: the render drawer is open (#/videos). */
export default function HomePage({ library, actions, drawer }) {
  const renders = useRenders();
  return (
    <div className="home">
      {actions &&
        createPortal(<RendersButton jobs={renders.jobs} onClick={() => swap(drawer ? '' : 'videos')} />, actions)}
      <h1 className="sr-only">Videos</h1>
      <Starts templates={library.templates} />
      <Recent renders={renders} />
      <div className="library-rows">
        <LibraryRow
          kind="characters"
          title="Characters"
          about="Designed once, used in any video."
          items={library.characters}
        />
        <LibraryRow kind="scenes" title="Scenes" about="Backdrops, lights and props." items={library.scenes} />
      </div>
      {drawer && (
        <Suspense>
          <RenderDrawer renders={renders} onClose={() => swap('')} />
        </Suspense>
      )}
    </div>
  );
}
