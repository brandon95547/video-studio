import { duration } from '../../shared/names.js';
import RenderDrawer from '../../shared/renders/RenderDrawer.jsx';
import { KINDS } from '../../shared/renders/renders.js';
import { Button } from '../../shared/ui/controls.jsx';
import { useWorkspace } from './workspace.js';

const ABOUT = {
  draft: 'Half size and quick, to check the timing and the acting.',
  final: 'Full size and full quality, ready to post.',
};

/** The render drawer in a video, with the draft and the final made of it. They are made from the top bar. */
export default function VideosDrawer({ onClose }) {
  const { name, board, videos } = useWorkspace();
  const { videos: made, error, renders, reveal } = videos;
  return (
    <RenderDrawer renders={renders} here={name} onClose={onClose}>
      {error && <p className="notice bad">{error}</p>}
      {Object.entries(KINDS).map(([kind, label]) => {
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
              <span className="hint">{ABOUT[kind]}</span>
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
    </RenderDrawer>
  );
}
