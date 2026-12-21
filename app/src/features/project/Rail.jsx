import { Icon } from '../../shared/ui/Icon.jsx';
import { TOOLS, useWorkspace } from './workspace.js';

/** The tools down the left side. Each opens its panel, or closes it when it is open. Keys 1 to 7 do the same. */
export default function Rail({ panel }) {
  const { open } = useWorkspace();
  return (
    <nav className="rail" aria-label="Tools">
      {TOOLS.map(([key, label, icon], i) => (
        <button
          key={key}
          type="button"
          aria-expanded={panel === key}
          aria-controls="slideout"
          aria-keyshortcuts={String(i + 1)}
          onClick={() => open(key)}
        >
          <Icon name={icon} large />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  );
}
