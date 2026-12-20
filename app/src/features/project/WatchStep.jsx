import { useCallback, useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { duration } from '../../shared/names.js';
import { Button, Choices } from '../../shared/ui/controls.jsx';

const KINDS = {
  draft: { label: 'Draft', about: 'Half size and quick, to check the timing and the acting.' },
  final: { label: 'Final', about: 'Full size and full quality, ready to post.' },
};

/** The videos made so far, and the one being made now. Asks again while work goes on. */
function useVideos(name, flush) {
  const [videos, setVideos] = useState(null);
  const [job, setJob] = useState(null);
  const [error, setError] = useState('');
  const load = useCallback(
    () =>
      flush()
        .then(() => api(`/projects/${name}/videos`))
        .then(
          ({ job: now, ...made }) => {
            setVideos(made);
            setJob(now);
          },
          (e) => setError(e.message),
        ),
    [name, flush],
  );
  useEffect(() => {
    load();
  }, [load]);

  const id = job?.id;
  useEffect(() => {
    if (!id) return undefined;
    const timer = setInterval(async () => {
      try {
        const now = await api(`/jobs/${id}`);
        if (now.state === 'waiting' || now.state === 'running') {
          setJob(now);
          return;
        }
        clearInterval(timer);
        if (now.state === 'failed') setError(now.error);
        load();
      } catch (e) {
        clearInterval(timer);
        setJob(null);
        setError(e.message);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [id, load]);

  const make = async (quality) => {
    setError('');
    try {
      setJob(await api(`/projects/${name}/videos`, { method: 'POST', json: { quality } }));
    } catch (e) {
      setError(e.message);
    }
  };
  return { videos, job, error, setError, make };
}

function Progress({ job }) {
  const part = job.total ? job.done / job.total : 0;
  const left = job.secondsLeft === null ? '' : `, about ${duration(job.secondsLeft)} left`;
  return (
    <div className="progress">
      <progress value={part} max={1} aria-label={`Making the ${job.quality}`} />
      <p>
        {job.state === 'waiting'
          ? 'Waiting for another video to finish…'
          : `Making the ${job.quality}: ${Math.round(part * 100)}%${left}`}
      </p>
      <Button onClick={() => api(`/jobs/${job.id}`, { method: 'DELETE' })}>Stop</Button>
    </div>
  );
}

export default function WatchStep({ name, draft, board }) {
  const { videos, job, error, setError, make } = useVideos(name, draft.flush);
  const [kind, setKind] = useState('draft');
  const video = videos?.[kind];
  const reveal = () =>
    api(`/projects/${name}/videos/reveal`, { method: 'POST', json: { quality: kind } }).catch((e) =>
      setError(e.message),
    );
  return (
    <div className="editor">
      <div className="stage">
        <div className={`frame ${board.format}`}>
          {video?.url ? (
            <video key={video.url} src={video.url} controls playsInline preload="metadata" />
          ) : (
            <span className="muted">No {kind} yet</span>
          )}
        </div>
      </div>
      <div className="panel">
        <Choices
          label="Show"
          value={kind}
          options={Object.entries(KINDS).map(([key, { label }]) => [key, label])}
          onChange={setKind}
        />
        <p>{KINDS[kind].about}</p>
        {error && <p className="notice bad">{error}</p>}
        {video?.url && !video.current && !job && (
          <p className="notice">You’ve changed the video since this {kind} was made.</p>
        )}
        {job && <Progress job={job} />}
        {!job && video && !video.current && (
          <>
            <Button kind="primary" onClick={() => make(kind)}>
              {video.url ? `Update the ${kind}` : `Make the ${kind}`}
            </Button>
            <p className="hint">Takes about {duration(video.estimate + 3)}. Only changed shots are drawn again.</p>
          </>
        )}
        {video?.url && <Button onClick={reveal}>Show in Finder</Button>}
      </div>
    </div>
  );
}
