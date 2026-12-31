import { CAPTIONS, textOf } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Clip } from './Clip.jsx';
import { usePhrases } from './sounds.jsx';

export function TitleTrack({ scale }) {
  const { board, playback } = useWorkspace();
  const { lengths, starts } = playback.times;
  return (
    <div className="track short">
      {board.shots.map(
        (s, i) =>
          s.title?.trim() && (
            <Clip
              key={s.id}
              kind="title"
              on={{ kind: 'title', shot: s.id }}
              left={starts[i] * scale}
              width={lengths[i] * scale}
              label={`Title in shot ${i + 1}`}
            >
              <span className="clip-label">{s.title}</span>
            </Clip>
          ),
      )}
    </div>
  );
}

/** The captions, phrase by phrase. They have one look for the whole video, so they are one clip. */
export function CaptionTrack({ scale }) {
  const { name, board, draft, shot, sel, playback } = useWorkspace();
  const phrases = usePhrases(name, draft.saved);
  const { lengths, starts, total } = playback.times;
  const { captions } = textOf(board);
  const off = captions === 'none';
  const look = CAPTIONS.find(([key]) => key === captions)[1];
  const shown = off
    ? []
    : board.shots.flatMap((s, i) =>
        (phrases[s.id] ?? [])
          .filter(({ start }) => start < lengths[i])
          .map(({ text, start, end }) => ({
            key: `${s.id} ${start}`,
            text,
            left: (starts[i] + start) * scale,
            width: Math.max(2, (Math.min(end, lengths[i]) - start) * scale - 2),
          })),
      );
  return (
    <div className="track short">
      <Clip
        kind={`caption ${off ? 'ghost' : ''}`}
        on={{ kind: 'captions', shot: shot.id }}
        left={0}
        width={total * scale}
        chosen={sel.kind === 'captions'}
        label={off ? 'Captions are off' : `Captions: ${look}`}
      >
        {shown.map(({ key, text, left, width }) => (
          <span key={key} className="phrase" style={{ left, width }}>
            {text}
          </span>
        ))}
        {!shown.length && (
          <span className="clip-label">{off ? 'Captions are off · select to turn them on' : `Captions · ${look}`}</span>
        )}
      </Clip>
    </div>
  );
}
