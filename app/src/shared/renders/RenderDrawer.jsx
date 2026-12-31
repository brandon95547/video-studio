import { useEffect, useRef, useState } from 'react';
import { api } from '../api.js';
import { ago } from '../names.js';
import { Button } from '../ui/controls.jsx';
import { Icon } from '../ui/Icon.jsx';
import { Progress } from '../ui/Progress.jsx';
import { KINDS, reveal, sorted } from './renders.js';
import './renders.css';

/** One video in a list: its title, which leads to it, what there is to say, and its button. */
function Row({ name, title, about, bad, children }) {
  return (
    <li className="render-row">
      <div>
        <a href={`#/video/${name}/videos`}>{title}</a>
        <p className={bad ? 'bad' : ''}>{about}</p>
      </div>
      {children}
    </li>
  );
}

function Group({ title, children }) {
  return (
    <section className="renders" aria-label={title}>
      <h3>{title}</h3>
      {children}
    </section>
  );
}

/**
 * Every video being made, waiting and finished, at the right edge. renders: from useRenders. here: the project that
 * is open, whose own videos are the children, so the finished list leaves them out.
 */
export default function RenderDrawer({ renders, here, children, onClose }) {
  const { jobs, ended, load } = renders;
  const [finished, setFinished] = useState(null);
  const [problem, setProblem] = useState('');
  const box = useRef(null);
  const tell = (e) => setProblem(e.message);

  useEffect(() => {
    api('/videos').then(setFinished, (e) => setProblem(e.message));
  }, [ended]);

  // The keyboard goes into the drawer, and back to what opened it.
  useEffect(() => {
    const before = document.activeElement;
    box.current?.focus({ preventScroll: true });
    return () => before?.isConnected && before.focus({ preventScroll: true });
  }, []);
  useEffect(() => {
    const key = (e) => {
      if (e.key === 'Escape' && !document.querySelector('dialog[open], [role=menu]')) onClose();
    };
    document.addEventListener('keydown', key);
    return () => document.removeEventListener('keydown', key);
  });

  const { making, waiting, failed } = sorted(jobs);
  const others = finished?.filter((video) => video.name !== here) ?? [];
  const error = renders.error || problem;
  const stop = (job) => api(`/jobs/${job.id}`, { method: 'DELETE' }).then(load, tell);

  return (
    <aside className="drawer" aria-labelledby="drawer-title" tabIndex={-1} ref={box}>
      <div className="slideout-head">
        <div>
          <h2 id="drawer-title">Videos made</h2>
          <p>One video is made at a time, and only its changed shots are drawn again.</p>
        </div>
        <button type="button" className="btn btn-quiet btn-icon" onClick={onClose} aria-label="Close (Escape)">
          <Icon name="close" />
        </button>
      </div>
      <div className="slideout-body">
        {error && <p className="notice bad">{error}</p>}
        {making.length > 0 && (
          <Group title="Being made">
            {making.map((job) => (
              <div key={job.id} className="job">
                <a href={`#/video/${job.project}/videos`}>{job.title}</a>
                <Progress job={job} what={`the ${job.quality}`} />
              </div>
            ))}
          </Group>
        )}
        {waiting.length > 0 && (
          <Group title="Waiting">
            <ul>
              {waiting.map((job) => (
                <Row
                  key={job.id}
                  name={job.project}
                  title={job.title}
                  about={`${KINDS[job.quality]}, made in its turn`}
                >
                  <Button size="small" aria-label={`Stop ${job.title}`} onClick={() => stop(job)}>
                    Stop
                  </Button>
                </Row>
              ))}
            </ul>
          </Group>
        )}
        {failed.length > 0 && (
          <Group title="Couldn’t be made">
            <ul>
              {failed.map((job) => (
                <Row key={job.id} name={job.project} title={job.title} about={job.error} bad />
              ))}
            </ul>
          </Group>
        )}
        {children && <Group title="This video">{children}</Group>}
        {others.length > 0 && (
          <Group title={here ? 'Other videos' : 'Finished'}>
            <ul>
              {others.map(({ name, title, quality, made }) => (
                <Row
                  key={`${name} ${quality}`}
                  name={name}
                  title={title}
                  about={`${KINDS[quality]} · Made ${ago(made)}`}
                >
                  <Button
                    size="small"
                    icon="folder"
                    aria-label={`Show the ${quality} of ${title} in Finder`}
                    onClick={() => reveal(name, quality).catch(tell)}
                  >
                    Show in Finder
                  </Button>
                </Row>
              ))}
            </ul>
          </Group>
        )}
        {!here && finished?.length === 0 && jobs.length === 0 && (
          <div className="empty">
            <Icon name="film" large />
            <h3>Nothing made yet</h3>
            <p>Open a video and choose Make draft. It shows here while it is made, and once it is finished.</p>
          </div>
        )}
      </div>
    </aside>
  );
}
