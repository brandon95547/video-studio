import { words } from '../../../shared/names.js';
import { Button, Choices, Select, Slider } from '../../../shared/ui/controls.jsx';
import { Icon } from '../../../shared/ui/Icon.jsx';
import * as edit from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group } from './Frame.jsx';

const named = (items) => Object.entries(items).map(([key, item]) => [key, item.name ?? words(key)]);
const across = (v) => v.toFixed(1);

/** One character in a shot: who, what they do, how they feel and where they stand. */
export default function MemberInspector() {
  const { board, change, shot, sel, select, open, place, library } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const member = shot.cast[sel.index];
  const who = library.characters[member.character]?.name ?? words(member.character);
  const set = (key) => (value) => change((b) => edit.editMember(b, shot.id, sel.index, { [key]: value }));
  const action = member.action ?? 'idle';
  const does = edit.ACTIONS.find(([key]) => key === action)?.[1] ?? library.moves[action]?.name ?? words(action);
  return (
    <Frame
      where={
        <>
          <button type="button" onClick={() => select({ kind: 'shot', shot: shot.id })}>
            Shot {at + 1} · {edit.shotName(shot, at + 1)}
          </button>
          <Icon name="right" />
        </>
      }
      title={who}
      foot={
        <Button
          kind="danger"
          icon="close"
          onClick={() => {
            change((b) => edit.removeMember(b, shot.id, sel.index));
            select({ kind: 'shot', shot: shot.id });
          }}
        >
          Take {who} out of this shot
        </Button>
      }
    >
      <Group>
        <Select
          label="Character"
          value={member.character}
          options={named(library.characters)}
          onChange={(key) => change((b) => edit.setCharacter(b, shot.id, sel.index, key, library.characters))}
        />
        <div className="field">
          <span className="label">Does</span>
          <button type="button" className="value-button" onClick={() => place !== 'moves' && open('moves')}>
            <span>{does}</span>
            <span className="go">
              Choose in Moves <Icon name="right" />
            </span>
          </button>
          {library.moves[action]?.about && <p className="hint">{library.moves[action].about}</p>}
        </div>
        <Choices label="Mood" value={member.mood ?? 'neutral'} options={edit.MOODS} onChange={set('mood')} />
      </Group>
      <Group title="Where">
        <Slider
          label="Place, left to right"
          min={-2}
          max={2}
          step={0.1}
          value={member.position?.[0] ?? 0}
          show={across}
          onChange={(x) => set('position')([x, member.position?.[1] ?? 0])}
        />
        {member.to && (
          <Slider
            label="Goes to, left to right"
            min={-2}
            max={2}
            step={0.1}
            value={member.to[0]}
            show={across}
            onChange={(x) => set('to')([x, member.to[1]])}
          />
        )}
        <Slider
          label={member.to ? 'Turned, once there' : 'Turned'}
          min={-60}
          max={60}
          step={5}
          value={member.turn ?? 0}
          show={(v) => `${v}°`}
          onChange={set('turn')}
        />
      </Group>
    </Frame>
  );
}
