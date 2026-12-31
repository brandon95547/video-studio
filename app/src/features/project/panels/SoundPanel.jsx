import { lazy, Suspense, useState } from 'react';
import { api } from '../../../shared/api.js';
import { Button, Select } from '../../../shared/ui/controls.jsx';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { editMusic, setRecording, shotName } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

const Recorder = lazy(() => import('../Recorder.jsx')); // asks for the microphone or camera only when used
const isVideo = (file) => file.type.startsWith('video/');

/** A tile that starts one way of giving the shot its sound. A file tile asks for a file. */
function Source({ icon, title, about, disabled, onClick, file }) {
  const inside = (
    <>
      <span className="source-icon">
        <Icon name={icon} />
      </span>
      <strong>{title}</strong>
      <span className="source-about">{about}</span>
    </>
  );
  if (file) {
    return (
      <label className={`source ${disabled ? 'is-off' : ''}`}>
        {inside}
        <input
          type="file"
          className="sr-only"
          accept="audio/*,video/*"
          disabled={disabled}
          onChange={(e) => {
            const [chosen] = e.target.files;
            e.target.value = '';
            if (chosen) file(chosen);
          }}
        />
      </label>
    );
  }
  return (
    <button type="button" className="source" disabled={disabled} onClick={onClick}>
      {inside}
    </button>
  );
}

/** Gives the shot on screen a voice, a song or a face, and the whole video its music. */
export default function SoundPanel() {
  const { name, board, change, shot, select, inspect, library, hear } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const [voice, setVoice] = useState(
    () => (library.voices.find((v) => v.name === 'Samantha') ?? library.voices[0])?.name ?? '',
  );
  const [recording, setRecordingWith] = useState(null); // 'voice' or 'face'
  const [busy, setBusy] = useState('');
  const [message, setMessage] = useState(null);
  const where = `/projects/${name}/shots/${shot.id}`;

  const keep = async (doing, work, after) => {
    setBusy(doing);
    setMessage(null);
    try {
      const made = await work();
      hear(made.audio, made.seconds);
      after(made);
    } catch (e) {
      setMessage({ text: e.message, bad: true });
    } finally {
      setBusy('');
    }
  };
  const shotGets = (made) => {
    change((b) => setRecording(b, shot.id, made));
    select({ kind: 'voice', shot: shot.id });
    if (made.seen < 0.9) {
      const seen = Math.round(made.seen * 100);
      setMessage({
        text: `Your face was seen in ${seen}% of the video. More light, or facing the camera more, would help.`,
      });
    }
  };
  const send = (body, face) =>
    keep(
      face ? 'Following your face…' : 'Saving the recording…',
      () => api(`${where}/recording?face=${face}`, { method: 'POST', body }),
      shotGets,
    );
  const song = (file) =>
    keep(
      'Saving the song…',
      () => api(`/projects/${name}/music`, { method: 'POST', body: file }),
      (made) => {
        change((b) => editMusic(b, { file: made.audio, name: file.name.replace(/\.[^.]+$/, ''), start: 0 }));
        select({ kind: 'music', shot: shot.id });
      },
    );

  return (
    <>
      <Body>
        <div className="group-head">
          Shot {at + 1} · {shotName(shot, at + 1)}
          {shot.audio ? <span className="chip ok">Has a recording</span> : <span className="chip">No sound yet</span>}
        </div>
        <p className="note read-line">{shot.line ? `“${shot.line}”` : 'No words in this shot'}</p>
        <div className="sources">
          <Source
            icon="mic"
            title="Record voice"
            about="Read the line into the mic"
            disabled={Boolean(busy)}
            onClick={() => setRecordingWith('voice')}
          />
          <Source
            icon="video"
            title="Film your face"
            about="The character copies your face"
            disabled={Boolean(busy)}
            onClick={() => setRecordingWith('face')}
          />
          <Source
            icon="file"
            title="Use a file"
            about="A sound or a video"
            disabled={Boolean(busy)}
            file={(f) => send(f, isVideo(f))}
          />
          <Source
            icon="laptop"
            title="Read by this Mac"
            about="In the voice below"
            disabled={Boolean(busy) || !shot.line?.trim()}
            onClick={() =>
              keep(
                'Reading the line…',
                () => api(`${where}/speak`, { method: 'POST', json: { line: shot.line, voice } }),
                shotGets,
              )
            }
          />
        </div>
        <Select
          label="Voice used by “Read by this Mac”"
          value={voice}
          options={library.voices.map((v) => [v.name, `${v.name} (${v.accent.slice(3)})`])}
          onChange={setVoice}
        />
        {busy && <p role="status">{busy}</p>}
        {message && <p className={`notice ${message.bad ? 'bad' : ''}`}>{message.text}</p>}
        {shot.audio && (
          <p className="hint">
            The recording is on the Voice track.{' '}
            <button type="button" className="link" onClick={() => inspect({ kind: 'voice', shot: shot.id })}>
              Select it
            </button>{' '}
            to choose who performs it, or to remove it.
          </p>
        )}
        <div className="group">
          <div className="group-head">Background music</div>
          <p className="hint">
            One song under the whole video. It starts over if it is short, and fades out at the end.
          </p>
          {board.music && (
            <p className="hint">
              {board.music.name || board.music.file} is on the Music track.{' '}
              <button type="button" className="link" onClick={() => inspect({ kind: 'music', shot: shot.id })}>
                Select it
              </button>{' '}
              for its volume and start.
            </p>
          )}
          <label className={`btn ${busy ? 'is-off' : ''}`}>
            <Icon name="upload" />
            {board.music ? 'Use another song' : 'Add a song'}
            <input
              type="file"
              className="sr-only"
              accept="audio/*,video/*"
              disabled={Boolean(busy)}
              onChange={(e) => {
                const [file] = e.target.files;
                e.target.value = '';
                if (file) song(file);
              }}
            />
          </label>
        </div>
      </Body>
      <Foot>
        <Icon name="clock" />
        Recordings stay on this Mac.
      </Foot>
      {recording && (
        <Suspense>
          <Recorder
            face={recording === 'face'}
            line={shot.line}
            onDone={(body) => {
              setRecordingWith(null);
              send(body, recording === 'face');
            }}
            onClose={() => setRecordingWith(null)}
          />
        </Suspense>
      )}
    </>
  );
}
