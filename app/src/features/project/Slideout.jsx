import { Suspense, useState } from 'react';
import { Icon } from '../../shared/ui/Icon.jsx';
import { TOOLS } from './workspace.js';

/**
 * The panel that slides out over the left of the workspace. It keeps showing its tool while it slides away,
 * and loads each tool the first time it opens.
 */
export default function Slideout({ panel, onClose }) {
  const [shown, setShown] = useState(panel);
  if (panel && panel !== shown) setShown(panel);
  const tool = TOOLS.find(([key]) => key === shown);
  const [, title, , about, Panel] = tool ?? [];
  return (
    <aside id="slideout" className={`slideout ${panel ? 'open' : ''}`} aria-labelledby="slideout-title">
      {tool && (
        <>
          <div className="slideout-head">
            <div>
              <h2 id="slideout-title">{title}</h2>
              <p>{about}</p>
            </div>
            <button type="button" className="btn btn-quiet btn-icon" onClick={onClose} aria-label="Close (Escape)">
              <Icon name="close" />
            </button>
          </div>
          <Suspense fallback={<div className="slideout-body" />}>
            <Panel />
          </Suspense>
        </>
      )}
    </aside>
  );
}
