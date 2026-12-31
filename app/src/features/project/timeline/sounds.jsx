import { useEffect, useState } from 'react';
import { api } from '../../../shared/api.js';
import { BAR, bars } from './scale.js';

const asked = new Map(); // a recording's name never gets other sound, so each is asked for once

function peaksOf(name, file) {
  const path = `/projects/${name}/waves/${encodeURIComponent(file)}`;
  if (!asked.has(path)) {
    const answer = api(path);
    asked.set(path, answer);
    answer.catch(() => asked.delete(path));
  }
  return asked.get(path);
}

/** The shape of a recording's sound, along its clip. Without it the clip still says what it is. */
export function Wave({ name, file, width, ...part }) {
  const [heard, setHeard] = useState({ file: '', peaks: [] });
  useEffect(() => {
    let old = false;
    peaksOf(name, file).then(
      (peaks) => !old && setHeard({ file, peaks }),
      (error) => console.error(`The sound of ${file} can't be drawn: ${error.message}`),
    );
    return () => {
      old = true;
    };
  }, [name, file]);
  if (heard.file !== file) return null;
  const line = bars(heard.peaks, { width, ...part })
    .map((top, i) => {
      const half = Math.max(2, top * 0.44);
      return `M${i * BAR + 2} ${50 - half}V${50 + half}`;
    })
    .join('');
  return (
    <svg className="wave" viewBox={`0 0 ${Math.max(1, width)} 100`} preserveAspectRatio="none" aria-hidden="true">
      <path d={line} />
    </svg>
  );
}

/** The captions as they come up in each shot, { shot id: [{ text, start, end }] }, asked for again after each save. */
export function usePhrases(name, saved) {
  const [phrases, setPhrases] = useState({});
  useEffect(() => {
    let old = false;
    api(`/projects/${name}/phrases`).then(
      (next) => !old && setPhrases(next),
      (error) => console.error(`The captions can't be laid out: ${error.message}`),
    );
    return () => {
      old = true;
    };
  }, [name, saved]);
  return phrases;
}
