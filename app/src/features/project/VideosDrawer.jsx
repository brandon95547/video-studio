import { duration } from '../../shared/names.js';
import { Button } from '../../shared/ui/controls.jsx';
import { Icon } from '../../shared/ui/Icon.jsx';
import { Progress } from '../../shared/ui/Progress.jsx';
import { useWorkspace } from './workspace.js';

const KINDS = [
  ['draft', 'Draft', 'Half size and quick, to check the timing and the acting.'],
  ['final', 'Final', 'Full size and full quality, ready to post.'],
];

/** The videos made of this storyboard, and the one being made. They are made from the top bar. */
export default function VideosDrawer({ onClose }) {
  const { board, videos } = useWorkspace();
  const { videos: made, job, error, reveal } = videos;
  return (
    <aside className="drawer" aria-labelledby="drawer-title">
      <div className="slideout-head">
        <div>
          <h2 id="drawer-title">Videos made</h2>
          <p>Drafts and finals of {board.title}. Only changed shots are drawn again.</p>
        </div>
        <button type="button" className="btn btn-quiet btn-icon" onClick={onClose} aria-label="Close (Escape)">
          <Icon name="close" />
        </button>
      </div>
      <div className="slideout-body">
        {error && <p className="notice bad">{error}</p>}
        {job && (
          <div className="job">
            <strong>Making the {job.quality}</strong>
            <Progress job={job} what={`the ${job.quality}`} waiting="Waiting for other work to finish…" />
          </div>
        )}
        {KINDS.map(([kind, label, about]) => {
          const video = made?.[kind];
          return (
            <section key={kind} className="made" aria-label={label}>
              <div className={`frame ${board.format}`}>
                {video?.url ? (
                  <video src={video.url} controls playsInline preload="metadata" />
                ) : (
                  <span className="hint">No {kind} yet</span>
                )}
              </div>
              <div className="made-words">
                <strong>{label}</strong>
                <span className="hint">{about}</span>
                {video && (
                  <span className={video.current ? 'chip ok' : 'chip'}>
                    {!video.url
                      ? `About ${duration(video.estimate + 3)} to make`
                      : video.current
                        ? 'Up to date'
                        : 'Older than your changes'}
                  </span>
                )}
                {video?.url && (
                  <Button size="small" icon="folder" onClick={() => reveal(kind)}>
                    Show in Finder
                  </Button>
                )}
              </div>
            </section>
          );
        })}
        <p className="hint">Make a draft or a final with the buttons at the top right.</p>
      </div>
    </aside>
  );
}
