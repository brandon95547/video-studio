import { recordingOf } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Clip } from './Clip.jsx';
import { Wave } from './sounds.jsx';

/** The recordings in the shots, and the music under all of them, with the shape of their sound. */
export function VoiceTrack({ scale }) {
  const { name, board, library, playback } = useWorkspace();
  const { lengths, starts } = playback.times;
  const performers = (s) =>
    s.cast
      .filter((m) => m.performance)
      .map((m) => library.characters[m.character]?.name ?? m.character)
      .join(', ');
  return (
    <div className="track">
      {board.shots.map(
        (s, i) =>
          s.audio && (
            <Clip
              key={s.id}
              kind="voice"
              on={{ kind: 'voice', shot: s.id }}
              left={starts[i] * scale}
              width={lengths[i] * scale}
              label={`Recording in shot ${i + 1}`}
            >
              <Wave name={name} file={s.audio} seconds={lengths[i]} width={lengths[i] * scale} />
              <span className="clip-label">
                {recordingOf(s) === 'sound' ? 'Voice' : 'Your face'}
                {performers(s) && ` · ${performers(s)}`}
              </span>
            </Clip>
          ),
      )}
    </div>
  );
}

export function MusicTrack({ scale }) {
  const { name, board, shot, sel, playback } = useWorkspace();
  const { music } = board;
  const { total } = playback.times;
  return (
    <div className="track">
      {music && (
        <Clip
          kind="music"
          on={{ kind: 'music', shot: shot.id }}
          left={0}
          width={total * scale}
          chosen={sel.kind === 'music'}
          label="Background music"
        >
          <Wave name={name} file={music.file} start={music.start ?? 0} seconds={total} width={total * scale} loop />
          <span className="clip-label">{music.name || music.file}</span>
        </Clip>
      )}
    </div>
  );
}
