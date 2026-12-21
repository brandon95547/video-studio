import { Field } from '../../../shared/ui/controls.jsx';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { editShot, lengthOf, shotName } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

/** What is said and what happens in each shot. Shots are added, moved and deleted on the timeline. */
export default function ScriptPanel() {
  const { board, change, shot: chosen, select, heard } = useWorkspace();
  const set = (id, key) => (e) => change((b) => editShot(b, id, { [key]: e.target.value }));
  return (
    <>
      <Body>
        {board.shots.map((shot, i) => (
          <section
            key={shot.id}
            className={`script-shot ${shot.id === chosen.id ? 'chosen' : ''}`}
            aria-label={`Shot ${i + 1}`}
            onFocus={() => shot.id !== chosen.id && select({ kind: 'shot', shot: shot.id })}
          >
            <div className="script-shot-head">
              <span className="number">{i + 1}</span>
              {shotName(shot, i + 1)}
              <span className="muted">{lengthOf(shot, heard).toFixed(1)} s</span>
            </div>
            <Field label="What is said">
              {(id) => (
                <textarea
                  id={id}
                  rows={2}
                  value={shot.line ?? ''}
                  placeholder="Leave empty for a shot with no words"
                  onChange={set(shot.id, 'line')}
                />
              )}
            </Field>
            <Field label="What happens">
              {(id) => <textarea id={id} rows={2} value={shot.note ?? ''} onChange={set(shot.id, 'note')} />}
            </Field>
          </section>
        ))}
      </Body>
      <Foot>
        <Icon name="film" />
        Add, move and delete shots on the timeline.
      </Foot>
    </>
  );
}
