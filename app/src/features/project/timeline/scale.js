/** The sums behind the timeline: how many pixels a second takes, the ruler's marks and the bars of a sound. */

export const ROOM = 24; // pixels kept free after the last shot
const CLOSEST = 240; // pixels a second, zoomed all the way in
const READABLE = 16; // what a video opens at, when showing all of it would make its shots too small to read

/** Pixels a second that show the whole video at once. */
export const fitting = (total, width) => Math.min(CLOSEST, Math.max(1, (width - ROOM) / total));

/** zoom: 'open' (as a video opens), 'fit' (all of it) or pixels a second. */
export function scaleOf(zoom, total, width) {
  if (typeof zoom === 'number') return zoom;
  const fit = fitting(total, width);
  return zoom === 'fit' ? fit : Math.max(fit, READABLE);
}

/** The zoom slider goes from 0 (all of it) to 100 (closest), each step the same share closer. */
export function sliderOf(scale, fit) {
  if (fit >= CLOSEST) return 0;
  const share = Math.log(scale / fit) / Math.log(CLOSEST / fit);
  return Math.round(100 * Math.min(1, Math.max(0, share)));
}
export const zoomAt = (slider, fit) => (slider <= 0 ? 'fit' : fit * (CLOSEST / fit) ** (slider / 100));

// Seconds between the ruler's numbers, and between its small marks.
const STEPS = [
  [1, 0.5],
  [2, 1],
  [5, 1],
  [10, 2],
  [15, 5],
  [30, 10],
  [60, 15],
  [120, 60],
  [300, 60],
  [600, 300],
];
const APART = 56; // pixels a number needs

/** The ruler's marks: [{ at, big }], where a big one has a number. */
export function ticks(total, scale) {
  const [big, small] = STEPS.find(([seconds]) => seconds * scale >= APART) ?? STEPS.at(-1);
  return Array.from({ length: Math.floor(total / small) + 1 }, (_, i) => ({
    at: i * small,
    big: (i * small) % big === 0,
  }));
}

const RATE = 20; // loudness values a second, as the server sends them (WAVE_RATE in media.py)
export const BAR = 4; // pixels from one bar to the next

/** How tall each bar of a sound is, 0 to 100. A song shorter than the video starts over. */
export function bars(peaks, { start = 0, seconds, width, loop = false }) {
  const count = Math.max(0, Math.floor(width / BAR));
  if (!peaks.length) return [];
  return Array.from({ length: count }, (_, i) => {
    const from = Math.floor((start + (i / count) * seconds) * RATE);
    const to = Math.max(from + 1, Math.ceil((start + ((i + 1) / count) * seconds) * RATE));
    let top = 0;
    for (let at = from; at < to; at++) top = Math.max(top, peaks[loop ? at % peaks.length : at] ?? 0);
    return top;
  });
}
