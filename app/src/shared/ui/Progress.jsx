import { useState } from 'react';
import { api } from '../api.js';
import { timeLeft } from '../names.js';
import { Icon } from './Icon.jsx';
import { Button } from './controls.jsx';

/**
 * How far a job is, in words and a bar, with a way to stop it. what: what it makes, as "the draft".
 * steps: the parts of a long job, [[step, label], …], shown as a list with the one it is on (job.step).
 * onStop: stops it, when that takes more than telling the studio.
 */
export function Progress({ job, what, waiting, steps, stop = 'Stop', stopping = 'Stopping…', onStop }) {
  const [asked, setAsked] = useState(false);
  const part = job.total ? job.done / job.total : 0;
  const doing = job.state === 'waiting' ? waiting : (job.stage ?? `Making ${what}`);
  const at = steps?.findIndex(([step]) => step === job.step);
  const end = async () => {
    setAsked(true);
    try {
      await (onStop ? onStop() : api(`/jobs/${job.id}`, { method: 'DELETE' }));
    } catch {
      setAsked(false); // it didn't hear: the button can be used again
    }
  };
  return (
    <div className="progress">
      {steps && (
        <ol className="steps">
          {steps.map(([step, label], i) => (
            <li key={step} className={i < at ? 'is-done' : ''} aria-current={i === at ? 'step' : undefined}>
              <span className="step-mark">{i < at ? <Icon name="check" /> : i + 1}</span>
              <span>
                {label}
                {i < at && <span className="sr-only"> (done)</span>}
              </span>
            </li>
          ))}
        </ol>
      )}
      <progress value={part} max={1} aria-label={`Making ${what}`} />
      <div className="progress-words">
        <p role="status">{doing}</p>
        {job.state !== 'waiting' && (
          <p className="progress-numbers">{[`${Math.round(part * 100)}%`, timeLeft(job)].filter(Boolean).join(', ')}</p>
        )}
      </div>
      <Button disabled={asked} onClick={end}>
        {asked ? stopping : stop}
      </Button>
    </div>
  );
}
