import { Icon } from '../ui/Icon.jsx';
import { isGoing } from './renders.js';

/** The top bar's button for the render drawer, with a dot while a video is being made. */
export default function RendersButton({ jobs, onClick }) {
  const busy = jobs.some(isGoing);
  return (
    <span className="badge-anchor">
      <button
        type="button"
        className="btn btn-quiet btn-icon"
        onClick={onClick}
        aria-label={busy ? 'Videos made, one being made now' : 'Videos made'}
        title="Videos made"
      >
        <Icon name="layers" />
      </button>
      {busy && <span className="badge" aria-hidden="true" />}
    </span>
  );
}
