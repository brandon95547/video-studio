import { useWorkspace } from '../workspace.js';

/** The inspector's frame: where the thing is, its name, a line about it, its settings, and its one way out. */
export default function Frame({ where, title, about, foot, children }) {
  return (
    <aside className="inspector" aria-label="Inspector">
      <div className="inspector-head">
        {where && <div className="where">{where}</div>}
        <h2>{title}</h2>
        {about && <p>{about}</p>}
      </div>
      <div className="inspector-body">{children}</div>
      {foot && <div className="inspector-foot">{foot}</div>}
    </aside>
  );
}

/** A set of settings under a heading, set apart from the one before. */
export function Group({ title, aside, children }) {
  return (
    <div className="group">
      {title && (
        <div className="group-head">
          {title}
          {aside && <span className="muted">{aside}</span>}
        </div>
      )}
      {children}
    </div>
  );
}

/** Opens a panel from inside a sentence: "drag them from Characters". It stays open if it is already. */
export function PanelLink({ to, children }) {
  const { open, place } = useWorkspace();
  return (
    <button type="button" className="link" onClick={() => place !== to && open(to)}>
      {children}
    </button>
  );
}
