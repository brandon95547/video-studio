import { Choices } from '../../../shared/ui/controls.jsx';
import { CAPTION_PLACES, CAPTIONS, editText, textOf } from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group, PanelLink } from './Frame.jsx';

/** The captions of every shot: how they show and where. */
export default function CaptionsInspector() {
  const { board, change, shot } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const text = textOf(board);
  const set = (key) => (value) => change((b) => editText(b, { [key]: value }));
  const captioned = text.captions !== 'none';
  const bumped = captioned && text.place === 'center' && shot.title?.trim() && shot.title_place === 'center';
  return (
    <Frame where="Captions · every shot" title="Captions" about="They show the script’s words, timed to the voice.">
      <Group>
        <Choices label="Style" value={text.captions} options={CAPTIONS} onChange={set('captions')} />
        {captioned && (
          <Choices label="Caption place" value={text.place} options={CAPTION_PLACES} onChange={set('place')} />
        )}
        {bumped && <p className="note">Shot {at + 1}’s title is in the center, so its captions go low.</p>}
        {captioned && !shot.line?.trim() && (
          <p className="note">Shot {at + 1} has no words in its script to caption.</p>
        )}
        <p className="hint">
          If you said something different, change <PanelLink to="script">the script</PanelLink> to match.
        </p>
      </Group>
    </Frame>
  );
}
