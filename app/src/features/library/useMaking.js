import { useRef, useState } from 'react';
import { api, send } from '../../shared/api.js';
import { useJob } from '../../shared/useJob.js';
import { buildingJob, sendingJob, stopped } from './making.js';

const drop = (id) => api(`/jobs/${id}`, { method: 'DELETE' });

/**
 * Sends a picture or a video to the studio and follows the character being made from it.
 * what: 'picture' or 'video', for the words. onDone(key) hears the character's name once it is made.
 *
 * now: how far it is, or null. problem: { text, again }, where again says the same try may work.
 */
export function useMaking(what, onDone) {
  const [part, setPart] = useState(null); // how much of the file has gone, while it goes
  const [job, setJob] = useState(null);
  const [problem, setProblem] = useState(null);
  const sending = useRef(null);

  useJob(job?.id, {
    update: setJob,
    end: async (last) => {
      setJob(null);
      if (last.state === 'failed') {
        setProblem({ text: last.again ? stopped(last.step, what) : last.error, again: last.again });
      }
      if (last.state !== 'done') return;
      try {
        await onDone(last.project.replace(/^figure:/, ''));
      } catch (e) {
        setProblem({ text: e.message, again: false });
      }
    },
    fail: (e) => {
      setJob(null);
      setProblem({ text: e.message, again: true });
    },
  });

  const start = async (path, file) => {
    const { signal } = (sending.current = new AbortController());
    setProblem(null);
    setPart(0);
    try {
      const begun = await send(path, file, { onPart: setPart, signal });
      if (signal.aborted) await drop(begun.id);
      else setJob(begun);
    } catch (e) {
      if (!signal.aborted) setProblem({ text: e.message, again: e.again });
    } finally {
      setPart(null);
    }
  };
  const cancel = async () => {
    if (job) await drop(job.id);
    else sending.current?.abort();
  };

  const now = job ? buildingJob(job) : part === null ? null : sendingJob(part, what);
  return { now, problem, start, cancel, clear: () => setProblem(null) };
}
