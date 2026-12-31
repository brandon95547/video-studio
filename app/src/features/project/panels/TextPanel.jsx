import { Button, Choices, Color } from '../../../shared/ui/controls.jsx';
import { editText, FONTS, textOf } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Body } from './Parts.jsx';

/** The lettering of every title and caption. Each title and the captions are changed in the inspector. */
export default function TextPanel() {
  const { board, change, shot, inspect } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const text = textOf(board);
  const set = (key) => (value) => change((b) => editText(b, { [key]: value }));
  return (
    <Body>
      <Choices label="Font" value={text.font} options={FONTS} onChange={set('font')} />
      <Color label="Highlight color" value={text.color} onChange={set('color')} />
      <p className="hint">The word being said, when captions follow the words.</p>
      <div className="group">
        <div className="group-head">Titles</div>
        {shot.title?.trim() ? (
          <p className="hint">Shot {at + 1} has a title. Select it on the Titles track to change it.</p>
        ) : (
          <Button icon="plus" onClick={() => inspect({ kind: 'title', shot: shot.id })}>
            Add a title to shot {at + 1}
          </Button>
        )}
      </div>
      <div className="group">
        <div className="group-head">Captions</div>
        <p className="hint">
          Captions come from the script.{' '}
          <button type="button" className="link" onClick={() => inspect({ kind: 'captions', shot: shot.id })}>
            Choose how they show
          </button>
          .
        </p>
      </div>
    </Body>
  );
}
