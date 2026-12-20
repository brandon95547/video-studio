import { api } from '../api.js';
import { duration } from '../names.js';
import { Button } from './controls.jsx';

/** How far a job is, in words and a bar, with a way to stop it. what: what it makes, as "the draft". */
export function Progress({ job, what, waiting, stop = 'Stop' }) {
  const part = job.total ? job.done / job.total : 0;
  const left = job.secondsLeft === null ? '' : `, about ${duration(job.secondsLeft)} left`;
  return (
    <div className="progress">
      <progress value={part} max={1} aria-label={`Making ${what}`} />
      <p role="status">
        {job.state === 'waiting' ? waiting : `${job.stage ?? `Making ${what}`}: ${Math.round(part * 100)}%${left}`}
      </p>
      <Button onClick={() => api(`/jobs/${job.id}`, { method: 'DELETE' })}>{stop}</Button>
    </div>
  );
}
