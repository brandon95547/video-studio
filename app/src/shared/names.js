/** A file name for a title, numbered when it is taken: "Big Sam" is big-sam, then big-sam-2. */
export function freeName(title, taken, fallback) {
  const base =
    title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '') || fallback;
  let name = base;
  for (let n = 2; taken.includes(name); n++) name = `${base}-${n}`;
  return name;
}

/** "night-stage" as words: Night stage. */
export function words(name) {
  const text = name.replaceAll('-', ' ');
  return text[0].toUpperCase() + text.slice(1);
}

/** Seconds as people say them: 8 s, 1 min 5 s, 12 min. */
export function duration(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  if (whole < 60) return `${whole} s`;
  const minutes = Math.floor(whole / 60);
  return minutes < 10 && whole % 60 ? `${minutes} min ${whole % 60} s` : `${Math.round(whole / 60)} min`;
}

/** How long a job still needs, in steps of 5 s so it doesn't flicker. Nothing until it can tell. */
export function timeLeft({ secondsLeft, late }) {
  if (late) return 'taking longer than usual';
  if (secondsLeft === null) return '';
  return secondsLeft <= 5 ? 'almost done' : `about ${duration(Math.ceil(secondsLeft / 5) * 5)} left`;
}

/** Seconds on a clock face: 0:08, 1:05. */
export const clock = (seconds) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

/** How long ago, as people say it: just now, 5 minutes ago, 1 hour ago, 3 days ago. `when` is in seconds. */
export function ago(when, now = Date.now() / 1000) {
  const minutes = Math.floor((now - when) / 60);
  const say = (n, unit) => `${n} ${unit}${n === 1 ? '' : 's'} ago`;
  if (minutes < 1) return 'just now';
  if (minutes < 60) return say(minutes, 'minute');
  if (minutes < 60 * 24) return say(Math.floor(minutes / 60), 'hour');
  return say(Math.floor(minutes / 60 / 24), 'day');
}
