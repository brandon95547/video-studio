import { useState } from 'react';
import { Button, Choices, Field } from '../../shared/ui/controls.jsx';
import { Confirm } from '../../shared/ui/Dialog.jsx';
import { addShot, editShot, moveShot, removeShot } from './board.js';

const SHAPES = [
  ['vertical', 'Vertical'],
  ['wide', 'Wide'],
  ['square', 'Square'],
];

export default function ScriptStep({ board, change }) {
  const [confirm, setConfirm] = useState(null);
  const remove = (shot, number) =>
    setConfirm({
      title: `Delete shot ${number}?`,
      text: 'Its words and its recording are deleted too.',
      label: 'Delete shot',
      run: async () => change((b) => removeShot(b, shot.id)),
    });
  return (
    <>
      <div className="row">
        <Field label="Title">
          {(id) => (
            <input
              id={id}
              type="text"
              maxLength={80}
              value={board.title}
              onChange={(e) => change((b) => ({ ...b, title: e.target.value }))}
            />
          )}
        </Field>
        <Choices
          label="Shape"
          value={board.format}
          options={SHAPES}
          onChange={(format) => change((b) => ({ ...b, format }))}
        />
      </div>
      <ol className="script">
        {board.shots.map((shot, i) => (
          <li key={shot.id} className="panel">
            <div className="panel-head">
              <h2>Shot {i + 1}</h2>
              <div className="tools">
                <Button kind="quiet" disabled={i === 0} onClick={() => change((b) => moveShot(b, shot.id, -1))}>
                  Move up
                </Button>
                <Button
                  kind="quiet"
                  disabled={i === board.shots.length - 1}
                  onClick={() => change((b) => moveShot(b, shot.id, 1))}
                >
                  Move down
                </Button>
                <Button kind="quiet" disabled={board.shots.length === 1} onClick={() => remove(shot, i + 1)}>
                  Delete
                </Button>
              </div>
            </div>
            <div className="row">
              <Field label="What is said">
                {(id) => (
                  <textarea
                    id={id}
                    rows={3}
                    value={shot.line ?? ''}
                    placeholder="Leave empty for a shot with no words"
                    onChange={(e) => change((b) => editShot(b, shot.id, { line: e.target.value }))}
                  />
                )}
              </Field>
              <Field label="What happens">
                {(id) => (
                  <textarea
                    id={id}
                    rows={3}
                    value={shot.note ?? ''}
                    onChange={(e) => change((b) => editShot(b, shot.id, { note: e.target.value }))}
                  />
                )}
              </Field>
            </div>
            <Button onClick={() => change((b) => addShot(b, shot.id))}>Add a shot after this</Button>
          </li>
        ))}
      </ol>
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </>
  );
}
