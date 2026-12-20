import { useState } from 'react';
import { words } from '../../shared/names.js';
import { Button, Choices, Select, Slider } from '../../shared/ui/controls.jsx';
import * as edit from './board.js';
import { Still, Strip, useStills } from './stills.jsx';

const inList = (items) => Object.entries(items).map(([key, item]) => [key, item.name ?? words(key)]);

function Member({ shot, member, index, change, characters, moves }) {
  const set = (key) => (value) => change((b) => edit.editMember(b, shot.id, index, { [key]: value }));
  const act = (action) => change((b) => edit.setAction(b, shot.id, index, action, moves));
  const who = characters[member.character]?.name ?? member.character;
  return (
    <fieldset className="member">
      <legend>{who}</legend>
      <Select
        label="Character"
        value={member.character}
        options={inList(characters)}
        onChange={(key) => change((b) => edit.setCharacter(b, shot.id, index, key, characters))}
      />
      <Select
        label="Does"
        hint={moves[member.action]?.about}
        value={member.action ?? 'idle'}
        options={edit.actionsFor(characters[member.character], moves)}
        onChange={act}
      />
      <Choices label="Mood" value={member.mood ?? 'neutral'} options={edit.MOODS} onChange={set('mood')} />
      <Slider
        label="Place, left to right"
        min={-2}
        max={2}
        step={0.1}
        value={member.position?.[0] ?? 0}
        show={(v) => v.toFixed(1)}
        onChange={(x) => set('position')([x, member.position?.[1] ?? 0])}
      />
      {member.to && (
        <Slider
          label="Goes to, left to right"
          min={-2}
          max={2}
          step={0.1}
          value={member.to[0]}
          show={(v) => v.toFixed(1)}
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
      <Button kind="quiet" onClick={() => change((b) => edit.removeMember(b, shot.id, index))}>
        Take {who} out of this shot
      </Button>
    </fieldset>
  );
}

export default function ShotsStep({ name, draft, board, change, library, first }) {
  const { stills, drawing, error } = useStills(name, first.stills, draft);
  const [chosen, setChosen] = useState(board.shots[0].id);
  const shot = board.shots.find((s) => s.id === chosen) ?? board.shots[0];
  const set = (key) => (value) => change((b) => edit.editShot(b, shot.id, { [key]: value }));
  return (
    <>
      <Strip board={board} stills={stills} drawing={drawing} chosen={shot.id} onChoose={setChosen} />
      {error && <p className="notice bad">{error}</p>}
      <div className="editor">
        <div className={`stage ${drawing ? 'is-waiting' : ''}`} aria-busy={drawing}>
          <div className={`frame ${board.format}`}>
            <Still src={stills[shot.id]} drawing={drawing} />
          </div>
          {drawing && stills[shot.id] && <span className="chip">Drawing…</span>}
          {shot.note && <p className="muted">{shot.note}</p>}
        </div>
        <div className="panel">
          <Select label="Scene" value={shot.scene} options={inList(library.scenes)} onChange={set('scene')} />
          <Choices label="Camera" value={shot.framing ?? 'medium'} options={edit.FRAMINGS} onChange={set('framing')} />
          <Choices label="Camera move" value={shot.move ?? 'still'} options={edit.MOVES} onChange={set('move')} />
          {shot.cast.map((member, i) => (
            <Member
              key={i}
              shot={shot}
              member={member}
              index={i}
              change={change}
              characters={library.characters}
              moves={library.moves}
            />
          ))}
          {shot.cast.length < edit.MAX_CAST && (
            <Select
              label="Add a character"
              value=""
              options={[['', 'Choose…'], ...inList(library.characters)]}
              onChange={(who) => who && change((b) => edit.addMember(b, shot.id, who))}
            />
          )}
        </div>
      </div>
    </>
  );
}
