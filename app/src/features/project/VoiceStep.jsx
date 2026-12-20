import { useState } from 'react';
import { api } from '../../shared/api.js';
import { Button, Choices, Select, Slider } from '../../shared/ui/controls.jsx';
import { clearRecording, editShot, performers, recordingOf, setPerformers, setRecording } from './board.js';
import Recorder from './Recorder.jsx';

const isVideo = (file) => file.type.startsWith('video/');

function ShotVoice({ name, shot, number, change, library, voice }) {
  const [recording, setRecordingWith] = useState(null); // 'voice' or 'face'
  const [busy, setBusy] = useState('');
  const [message, setMessage] = useState(null);
  const at = `/projects/${name}/shots/${shot.id}`;
  const kept = recordingOf(shot);
  const isFace = kept && kept !== 'sound';

  const keep = async (doing, work) => {
    setBusy(doing);
    setMessage(null);
    try {
      const made = await work();
      change((b) => setRecording(b, shot.id, made));
      if (made.seen < 0.9) {
        const text = `Your face was seen in ${Math.round(made.seen * 100)}% of the video. More light, or facing the camera more, would help.`;
        setMessage({ text });
      }
    } catch (e) {
      setMessage({ text: e.message, bad: true });
    } finally {
      setBusy('');
    }
  };
  const send = (body, face) =>
    keep(face ? 'Following your face…' : 'Saving the recording…', () =>
      api(`${at}/recording?face=${face}`, { method: 'POST', body }),
    );
  const done = (body) => {
    setRecordingWith(null);
    send(body, recording === 'face');
  };

  return (
    <li className="panel">
      <div className="panel-head">
        <h2>Shot {number}</h2>
        {kept && <span className="chip">{isFace ? 'Your face' : 'Voice or sound'}</span>}
      </div>
      <p className="read-line">{shot.line || <span className="muted">No words in this shot</span>}</p>
      {shot.audio && <audio controls preload="metadata" src={`/media/${name}/audio/${shot.audio}`} />}
      <div className="tools">
        <Button disabled={Boolean(busy)} onClick={() => setRecordingWith('voice')}>
          Record voice
        </Button>
        <Button disabled={Boolean(busy)} onClick={() => setRecordingWith('face')}>
          Film your face
        </Button>
        <label className={`btn btn-plain ${busy ? 'is-off' : ''}`}>
          Use a file
          <input
            type="file"
            className="sr-only"
            accept="audio/*,video/*"
            disabled={Boolean(busy)}
            onChange={(e) => {
              const [file] = e.target.files;
              e.target.value = '';
              if (file) send(file, isVideo(file));
            }}
          />
        </label>
        <Button
          disabled={Boolean(busy) || !shot.line?.trim()}
          onClick={() =>
            keep('Reading the line…', () => api(`${at}/speak`, { method: 'POST', json: { line: shot.line, voice } }))
          }
        >
          Read by this Mac
        </Button>
        {kept && (
          <Button kind="quiet" disabled={Boolean(busy)} onClick={() => change((b) => clearRecording(b, shot.id))}>
            Remove
          </Button>
        )}
      </div>
      {busy && <p role="status">{busy}</p>}
      {message && <p className={`notice ${message.bad ? 'bad' : ''}`}>{message.text}</p>}
      {kept && shot.cast.length > 0 && (
        <Choices
          many
          label="Who performs it"
          value={performers(shot)}
          options={shot.cast.map((m, i) => [String(i), library.characters[m.character]?.name ?? m.character])}
          onChange={(who) => change((b) => setPerformers(b, shot.id, who, kept))}
        />
      )}
      {!shot.audio && !isFace && (
        <Slider
          label="Length"
          min={1}
          max={20}
          step={0.5}
          value={shot.seconds}
          show={(v) => `${v} s`}
          onChange={(seconds) => change((b) => editShot(b, shot.id, { seconds }))}
        />
      )}
      {recording && (
        <Recorder face={recording === 'face'} line={shot.line} onDone={done} onClose={() => setRecordingWith(null)} />
      )}
    </li>
  );
}

export default function VoiceStep({ name, board, change, library }) {
  const [voice, setVoice] = useState(
    () => (library.voices.find((v) => v.name === 'Samantha') ?? library.voices[0])?.name ?? '',
  );
  return (
    <>
      <p className="lead">
        Give each shot a voice, a song, or your own face. The characters copy it, and the shot becomes as long as the
        recording. Choose more than one character under “Who performs it” and they all play your take.
      </p>
      <div className="row">
        <Select
          label="Voice used by “Read by this Mac”"
          value={voice}
          options={library.voices.map((v) => [v.name, `${v.name} (${v.accent.slice(3)})`])}
          onChange={setVoice}
        />
      </div>
      <ol className="script">
        {board.shots.map((shot, i) => (
          <ShotVoice
            key={shot.id}
            name={name}
            shot={shot}
            number={i + 1}
            change={change}
            library={library}
            voice={voice}
          />
        ))}
      </ol>
    </>
  );
}
