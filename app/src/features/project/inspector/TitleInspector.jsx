import { Choices, Field } from '../../../shared/ui/controls.jsx';
import { editShot, TITLE_PLACES } from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group, PanelLink } from './Frame.jsx';

/** A shot's title: the big words on screen, and where they sit. */
export default function TitleInspector() {
  const { board, change, shot } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const set = (key) => (value) => change((b) => editShot(b, shot.id, { [key]: value }));
  return (
    <Frame
      where={`Title · shot ${at + 1}`}
      title={`Title in shot ${at + 1}`}
      about={
        <>
          Big words on screen, in the lettering set in <PanelLink to="text">Text</PanelLink>.
        </>
      }
    >
      <Group>
        <Field label="Big words on screen" hint="Leave empty for no title. Keep it short: three to six words.">
          {(id) => (
            <input
              id={id}
              type="text"
              maxLength={80}
              autoFocus={!shot.title}
              value={shot.title ?? ''}
              onChange={(e) => set('title')(e.target.value)}
            />
          )}
        </Field>
        <Choices
          label="Title place"
          value={shot.title_place ?? 'top'}
          options={TITLE_PLACES}
          onChange={set('title_place')}
        />
      </Group>
    </Frame>
  );
}
