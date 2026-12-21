import { useState } from 'react';
import { words } from '../../../shared/names.js';
import { libraryPicture } from '../../../shared/pictures.js';
import { Button, Choices, Select, Slider } from '../../../shared/ui/controls.jsx';
import { Confirm } from '../../../shared/ui/Dialog.jsx';
import { Icon } from '../../../shared/ui/Icon.jsx';
import * as edit from '../board.js';
import { useWorkspace } from '../workspace.js';
import Frame, { Group, PanelLink } from './Frame.jsx';

const nameOf = (items, key) => items[key]?.name ?? words(key);
const named = (items) => Object.entries(items).map(([key]) => [key, nameOf(items, key)]);

export default function ShotInspector() {
  const { board, change, shot, select, library, heard } = useWorkspace();
  const [confirm, setConfirm] = useState(null);
  const at = board.shots.indexOf(shot);
  const set = (key) => (value) => change((b) => edit.editShot(b, shot.id, { [key]: value }));
  const moveOf = (action) => edit.ACTIONS.find(([key]) => key === action)?.[1] ?? library.moves[action]?.name;
  const moodOf = (mood) => edit.MOODS.find(([key]) => key === mood)?.[1];
  const remove = () =>
    setConfirm({
      title: `Delete shot ${at + 1}?`,
      text: 'Its words and its recording are deleted too.',
      label: 'Delete shot',
      run: async () => change((b) => edit.removeShot(b, shot.id)),
    });
  return (
    <Frame
      where={`Shot ${at + 1} of ${board.shots.length}`}
      title={edit.shotName(shot, at + 1)}
      about={
        <>
          {shot.note || 'No note yet.'} <PanelLink to="script">Edit in Script</PanelLink>
        </>
      }
      foot={
        <Button kind="danger" icon="trash" disabled={board.shots.length === 1} onClick={remove}>
          Delete shot
        </Button>
      }
    >
      <Group>
        <Select label="Scene" value={shot.scene} options={named(library.scenes)} onChange={set('scene')} />
        <Choices label="Camera" value={shot.framing ?? 'medium'} options={edit.FRAMINGS} onChange={set('framing')} />
        <Choices label="Camera move" value={shot.move ?? 'still'} options={edit.MOVES} onChange={set('move')} />
        {shot.audio ? (
          <div className="field">
            <span className="label">Length</span>
            <p className="note">{edit.lengthOf(shot, heard).toFixed(1)} s, as long as its recording.</p>
          </div>
        ) : (
          <Slider
            label="Length"
            min={1}
            max={20}
            step={0.5}
            value={shot.seconds}
            show={(v) => `${v} s`}
            onChange={set('seconds')}
          />
        )}
      </Group>
      <Group title="In this shot" aside={`${shot.cast.length} of ${edit.MAX_CAST}`}>
        {shot.cast.map((member, i) => (
          <button
            key={i}
            type="button"
            className="cast-row"
            onClick={() => select({ kind: 'member', shot: shot.id, index: i })}
          >
            <img
              src={libraryPicture('characters', member.character, library.characters[member.character] ?? {})}
              alt=""
              width="36"
              height="45"
            />
            <span>
              <strong>{nameOf(library.characters, member.character)}</strong>
              <span>
                {moveOf(member.action ?? 'idle')} · {moodOf(member.mood ?? 'neutral')}
              </span>
            </span>
            <Icon name="right" />
          </button>
        ))}
        {shot.cast.length < edit.MAX_CAST && (
          <p className="hint">
            To add someone, drag them from <PanelLink to="characters">Characters</PanelLink> onto the picture.
          </p>
        )}
      </Group>
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </Frame>
  );
}
