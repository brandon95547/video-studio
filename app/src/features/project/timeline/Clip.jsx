import { useWorkspace } from '../workspace.js';

/** One clip on a track. Selecting it shows it in the inspector. on: what it selects. */
export function Clip({ kind, on, left, width, label, chosen, children, ...rest }) {
  const { sel, inspect } = useWorkspace();
  const pressed = chosen ?? (sel.kind === on.kind && sel.shot === on.shot);
  return (
    <button
      type="button"
      className={`clip ${kind} ${pressed ? 'chosen' : ''}`}
      style={{ left, width }}
      aria-pressed={pressed}
      aria-label={label}
      onClick={() => inspect(on)}
      {...rest}
    >
      {children}
    </button>
  );
}
