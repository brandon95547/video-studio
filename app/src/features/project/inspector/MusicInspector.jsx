import { useState } from 'react';
import { clock } from '../../../shared/names.js';
import { Button, Choices, Slider } from '../../../shared/ui/controls.jsx';
import { editMusic, removeMusic } from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group, PanelLink } from './Frame.jsx';

/** The song under the whole video: how loud, where it starts, and whether it dips for speech. */
export default function MusicInspector() {
  const { name, board, change, heard } = useWorkspace();
  const { music } = board;
  const [length, setLength] = useState(heard[music.file] ?? 0);
  return (
    <Frame
      where="Background music · the whole video"
      title={music.name || music.file}
      about="It starts over if it is short, and fades out at the end."
      foot={
        <Button kind="danger" icon="trash" onClick={() => change(removeMusic)}>
          Remove song
        </Button>
      }
    >
      <Group>
        <audio
          controls
          preload="metadata"
          src={`/media/${name}/audio/${music.file}`}
          onLoadedMetadata={(e) => setLength(e.target.duration)}
        />
        <Slider
          label="Volume, next to the voice"
          min={0.05}
          max={1}
          value={music.volume}
          show={(v) => `${Math.round(v * 100)}%`}
          onChange={(volume) => change((b) => editMusic(b, { volume }))}
        />
        <Slider
          label="Start the song at"
          min={0}
          max={Math.max(music.start, Math.floor(length) - 1, 1)}
          step={1}
          value={music.start}
          show={clock}
          onChange={(start) => change((b) => editMusic(b, { start }))}
        />
        <Choices
          label="While someone speaks"
          value={music.duck ? 'duck' : 'same'}
          options={[
            ['duck', 'Turn it down'],
            ['same', 'Leave it'],
          ]}
          onChange={(choice) => change((b) => editMusic(b, { duck: choice === 'duck' }))}
        />
        <p className="hint">
          To use another song, open <PanelLink to="sound">Sound</PanelLink>.
        </p>
      </Group>
    </Frame>
  );
}
