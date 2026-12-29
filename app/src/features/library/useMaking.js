import { useEffect, useRef, useState } from 'react';
import { api, send } from '../../shared/api.js';
import { useJob } from '../../shared/useJob.js';
import { buildingJob, followed, sendingJob, stopped } from './making.js';

const drop = (id) => api(`/jobs/${id}`, { method: 'DELETE' });

/**
 * The one character being made from a picture or a video. It lives with the app, not with a page or a dialog, so
 * the making goes on wherever the person is, and is found again after a reload.
 * onDone(key) hears the character's name once it is made, and answers with the character.
 *
 * run: what is being made: { what: 'picture' or 'video', title, file }, with no file after a reload.
 * now: how far it is, or null. made: { key, character } once it is done. problem: { text, again }, where again
 * says the same try may work. clear() puts away how the last one ended.
 */
export function useMaking(onDone) {
  const [run, setRun] = useState(null);
  const [part, setPart] = useState(null); // how much of the file has gone, while it goes
  const [job, setJob] = useState(null);
  const [made, setMade] = useState(null);
  const [problem, setProblem] = useState(null);
  const sending = useRef(null);

  useEffect(() => {
    let over = false;
    api('/figures').then(
      ({ job: going }) => {
        if (over || !going || sending.current) return;
        setRun(followed(going));
        setJob(going);
      },
      () => {}, // the page's own first question already says that the studio isn't answering
    );
    return () => {
      over = true;
    };
  }, []);

  useJob(job?.id, {
    update: setJob,
    end: async (last) => {
      if (last.state === 'done') {
        const key = last.project.replace(/^figure:/, '');
        try {
          setMade({ key, character: await onDone(key) });
        } catch (e) {
          setProblem({ text: e.message, again: false });
        }
      } else if (last.state === 'failed') {
        setProblem({ text: last.again ? stopped(last.step, run.what, run.file) : last.error, again: last.again });
      }
      setJob(null);
    },
    fail: (e) => {
      setJob(null);
      setProblem({ text: e.message, again: true });
    },
  });

  const clear = () => {
    setMade(null);
    setProblem(null);
  };
  /** path: where the file goes. about: the run, as above. */
  const start = async (path, about) => {
    const { signal } = (sending.current = new AbortController());
    clear();
    setRun(about);
    setPart(0);
    try {
      const begun = await send(path, about.file, { onPart: setPart, signal });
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

  const now = job ? buildingJob(job) : part === null ? null : sendingJob(part, run.what);
  return { run, now, made, problem, start, cancel, clear };
}
