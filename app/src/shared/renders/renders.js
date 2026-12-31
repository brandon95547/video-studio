import { api } from '../api.js';

/** The kinds of video, as people read them. */
export const KINDS = { draft: 'Draft', final: 'Final' };

export const isGoing = (job) => job.state === 'waiting' || job.state === 'running';

/** The jobs by where they are. */
export const sorted = (jobs) => ({
  making: jobs.filter((job) => job.state === 'running'),
  waiting: jobs.filter((job) => job.state === 'waiting'),
  failed: jobs.filter((job) => job.state === 'failed'),
});

/** If a job that was going in one answer has ended by the next. */
export const hasEnded = (before, after) =>
  before.some((job) => isGoing(job) && !after.some((now) => now.id === job.id && isGoing(now)));

/** The jobs with a new one last, which takes the place of an earlier try at the same video. */
export const withJob = (jobs, made) => [
  ...jobs.filter((job) => job.project !== made.project || job.quality !== made.quality),
  made,
];

/** Shows a finished video in Finder. */
export const reveal = (name, quality) => api(`/projects/${name}/videos/reveal`, { method: 'POST', json: { quality } });
