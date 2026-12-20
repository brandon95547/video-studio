import { useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { words } from '../../shared/names.js';
import { Button, Choices, Select, Slider } from '../../shared/ui/controls.jsx';
import * as edit from './board.js';

const inList = (items) => Object.entries(items).map(([key, item]) => [key, item.name ?? words(key)]);

/** The shots' pictures, drawn again after each save. The old ones stay until then. */
function useStills(name, first, { saved, busy }) {
  const [stills, setStills] = useState(first);
  const [state, setState] = useState({ drawn: -1, error: '' });
  useEffect(() => {
    let old = false;
    api(`/projects/${name}/stills`).then(
      (next) => {
        if (old) return;
        setStills(next);
        setState({ drawn: saved, error: '' });
      },
      (e) => !old && setState({ drawn: saved, error: e.message }),
    );
    return () => {
      old = true;
    };
  }, [name, saved]);
  return { stills, drawing: busy || state.drawn !== saved, error: state.error };
}

function Member({ shot, member, index, change, characters }) {
  const set = (key) => (value) => change((b) => edit.editMember(b, shot.id, index, { [key]: value }));
  const who = characters[member.character]?.name ?? member.character;
  return (
    <fieldset className="member">
      <legend>{who}</legend>
      <Select label="Character" value={member.character} options={inList(characters)} onChange={set('character')} />
      <Choices label="Does" value={member.action ?? 'idle'} options={edit.ACTIONS} onChange={set('action')} />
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
      <Slider
        label="Turned"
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
  const picture = (id) =>
    stills[id] ? <img src={stills[id]} alt="" /> : <span className="muted">{drawing ? 'Drawing…' : 'No picture'}</span>;
  return (
    <>
      <div className="strip" role="group" aria-label="Shots">
        {board.shots.map((s, i) => (
          <button key={s.id} type="button" aria-pressed={s.id === shot.id} onClick={() => setChosen(s.id)}>
            <span className={`frame ${board.format}`}>{picture(s.id)}</span>
            <span>Shot {i + 1}</span>
          </button>
        ))}
      </div>
      {error && <p className="notice bad">{error}</p>}
      <div className="editor">
        <div className={`stage ${drawing ? 'is-waiting' : ''}`} aria-busy={drawing}>
          <div className={`frame ${board.format}`}>{picture(shot.id)}</div>
          {drawing && stills[shot.id] && <span className="chip">Drawing…</span>}
          {shot.note && <p className="muted">{shot.note}</p>}
        </div>
        <div className="panel">
          <Select label="Scene" value={shot.scene} options={inList(library.scenes)} onChange={set('scene')} />
          <Choices label="Camera" value={shot.framing ?? 'medium'} options={edit.FRAMINGS} onChange={set('framing')} />
          <Choices label="Camera move" value={shot.move ?? 'still'} options={edit.MOVES} onChange={set('move')} />
          {shot.cast.map((member, i) => (
            <Member key={i} shot={shot} member={member} index={i} change={change} characters={library.characters} />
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
