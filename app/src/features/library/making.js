/** A character being made from a picture or a video: its steps, and how far along the whole of it is. */

// Sending the file comes first and is the app's own; the studio names the other two (figures.py, scans.py).
export const STEPS = [
  ['upload', 'Uploading'],
  ['build', 'Building the model'],
  ['finish', 'Finishing up'],
];

const SENT = 5; // percent of the bar that sending the file takes

/** The file on its way, as a job the progress bar can show. part: how much has gone, from 0 to 1. */
export const sendingJob = (part, what) => ({
  state: 'running',
  step: 'upload',
  stage: part < 1 ? `Sending your ${what}` : `Checking your ${what}`,
  done: part * SENT,
  total: 100,
  secondsLeft: null,
});

/** The studio's job, with the sending counted as done. */
export const buildingJob = (job) => ({
  ...job,
  step: job.step ?? 'build',
  done: SENT + (job.total ? job.done / job.total : 0) * (100 - SENT),
  total: 100,
});

/** What is known of a character that was already being made when the page opened. job: the studio's. */
export const followed = (job) => ({ what: job.quality === 'scan' ? 'video' : 'picture', title: job.title, file: null });

/** The making in a few words, for the top bar: { icon, word, label }, or null when there is nothing to say. */
export function summary({ run, now, made, problem }) {
  if (now) {
    const word = now.state === 'waiting' ? 'Waiting' : `${Math.round((100 * now.done) / now.total)}%`;
    return { icon: 'clock', word, label: `Making ${run.title}: ${word}` };
  }
  if (made) return { icon: 'check', word: 'Ready', label: `${run.title} is ready` };
  if (problem) return { icon: 'close', word: 'Stopped', label: `${run.title} couldn’t be made` };
  return null;
}

/** What to say when the making stopped for no fault of the person's. step: where it was. kept: the file is at hand. */
export function stopped(step, what, kept) {
  const during = STEPS.find(([key]) => key === step)?.[1].toLowerCase() ?? 'starting';
  return `It stopped while ${during}. Nothing you did caused it${kept ? `, and your ${what} is still here` : ''}.`;
}
