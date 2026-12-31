import { Suspense, useState } from 'react';
import { Icon } from '../../shared/ui/Icon.jsx';
import { TOOLS } from './workspace.js';

/**
 * The open tool's panel, beside the rail. On a wide screen it moves the picture over; on a small one it slides over
 * it, and keeps showing its tool while it slides away. Each tool loads the first time it opens. children: its divider.
 */
export default function Slideout({ panel, onClose, children }) {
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
          {children}
        </>
      )}
    </aside>
  );
}
