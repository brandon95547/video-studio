import { useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { useSaved } from '../../shared/useSaved.js';
import { SaveState } from '../../shared/ui/controls.jsx';
import ScriptStep from './ScriptStep.jsx';
import ShotsStep from './ShotsStep.jsx';
import StyleStep from './StyleStep.jsx';
import TextStep from './TextStep.jsx';
import VoiceStep from './VoiceStep.jsx';
import WatchStep from './WatchStep.jsx';

const STEPS = [
  ['script', 'Script', ScriptStep],
  ['voice', 'Sound', VoiceStep],
  ['style', 'Style', StyleStep],
  ['shots', 'Shots', ShotsStep],
  ['text', 'Text', TextStep],
  ['watch', 'Watch', WatchStep],
];

function Project({ name, step, first, library }) {
  const draft = useSaved(first.storyboard, (value) => api(`/projects/${name}`, { method: 'PUT', json: value }));
  const at = Math.max(
    0,
    STEPS.findIndex(([key]) => key === step),
  );
  const Step = STEPS[at][2];
  const next = STEPS[at + 1];
  return (
    <div className="page">
      <div className="page-head">
        <h1>{draft.value.title}</h1>
        <SaveState {...draft} />
      </div>
      <nav className="steps" aria-label="Steps">
        {STEPS.map(([key, label], i) => (
          <a key={key} href={`#/video/${name}/${key}`} aria-current={i === at ? 'step' : undefined}>
            <span aria-hidden="true">{i + 1}</span>
            {label}
          </a>
        ))}
      </nav>
      <Step name={name} draft={draft} board={draft.value} change={draft.change} library={library} first={first} />
      {next && (
        <div className="next">
          <a className="btn btn-primary" href={`#/video/${name}/${next[0]}`}>
            Next: {next[1]}
          </a>
        </div>
      )}
    </div>
  );
}

export default function ProjectPage({ name, step, library }) {
  const [first, setFirst] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    api(`/projects/${name}`).then(setFirst, (e) => setError(e.message));
  }, [name]);
  if (error) return <p className="notice bad">{error}</p>;
  return first && <Project name={name} step={step} first={first} library={library} />;
}
