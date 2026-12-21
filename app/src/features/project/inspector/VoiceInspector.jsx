import { Button, Choices } from '../../../shared/ui/controls.jsx';
import * as edit from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group, PanelLink } from './Frame.jsx';

/** A shot's recording: who performs it, or take it away. Recording again is in the Sound panel. */
export default function VoiceInspector() {
  const { name, board, change, shot, library, heard } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const kept = edit.recordingOf(shot);
  const face = kept !== 'sound';
  return (
    <Frame
      where={`Recording · shot ${at + 1}`}
      title={face ? 'Your face and voice' : 'Voice or sound'}
      about="The shot is as long as this recording."
      foot={
        <Button kind="danger" icon="trash" onClick={() => change((b) => edit.clearRecording(b, shot.id))}>
          Remove recording
        </Button>
      }
    >
      <Group>
        <audio controls preload="metadata" src={`/media/${name}/audio/${shot.audio}`} />
        <p className="hint">{edit.lengthOf(shot, heard).toFixed(1)} s</p>
        {shot.cast.length > 0 && (
          <Choices
            many
            label="Who performs it"
            value={edit.performers(shot)}
            options={shot.cast.map((m, i) => [String(i), library.characters[m.character]?.name ?? m.character])}
            onChange={(who) => change((b) => edit.setPerformers(b, shot.id, who, kept))}
          />
        )}
        <p className="hint">
          Choose more than one and they all play the same take. To record again or use another file, open{' '}
          <PanelLink to="sound">Sound</PanelLink>.
        </p>
      </Group>
    </Frame>
  );
}
