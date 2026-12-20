import { useState } from 'react';
import { Choices, Color, Field } from '../../shared/ui/controls.jsx';
import { CAPTIONS, CAPTION_PLACES, FONTS, TITLE_PLACES, editShot, editText, textOf } from './board.js';
import { Still, Strip, useStills } from './stills.jsx';

export default function TextStep({ name, draft, board, change, first }) {
  const { stills, drawing, error } = useStills(name, first.stills, draft);
  const [chosen, setChosen] = useState(board.shots[0].id);
  const shot = board.shots.find((s) => s.id === chosen) ?? board.shots[0];
  const text = textOf(board);
  const setText = (key) => (value) => change((b) => editText(b, { [key]: value }));
  const setShot = (key) => (value) => change((b) => editShot(b, shot.id, { [key]: value }));
  const captioned = text.captions !== 'none';
  const bumped = captioned && text.place === 'center' && shot.title?.trim() && shot.title_place === 'center';
  return (
    <>
      <Strip board={board} stills={stills} drawing={drawing} chosen={shot.id} onChoose={setChosen} />
      {error && <p className="notice bad">{error}</p>}
      <div className="editor">
        <div className="stage">
          <div className={`frame ${board.format}`}>
            <Still src={stills[shot.id]} drawing={drawing} />
            {stills[shot.id] && (
              <img
                className="words"
                src={`/api/projects/${name}/shots/${shot.id}/text?v=${draft.saved}`}
                alt={[shot.title, captioned && shot.line].filter(Boolean).join('. ')}
              />
            )}
          </div>
        </div>
        <div className="stack">
          <section className="panel" aria-label="Title">
            <h2>Title in shot {board.shots.indexOf(shot) + 1}</h2>
            <Field label="Big words on screen" hint="Leave empty for no title. Keep it short: three to six words.">
              {(id) => (
                <input
                  id={id}
                  type="text"
                  maxLength={80}
                  value={shot.title ?? ''}
                  onChange={(e) => setShot('title')(e.target.value)}
                />
              )}
            </Field>
            <Choices
              label="Title place"
              value={shot.title_place ?? 'top'}
              options={TITLE_PLACES}
              onChange={setShot('title_place')}
            />
          </section>
          <section className="panel" aria-label="Captions">
            <h2>Captions in every shot</h2>
            <Choices label="Style" value={text.captions} options={CAPTIONS} onChange={setText('captions')} />
            {captioned && (
              <>
                <Choices
                  label="Caption place"
                  value={text.place}
                  options={CAPTION_PLACES}
                  onChange={setText('place')}
                />
                {bumped && <p className="hint">This shot’s title is in the center, so its captions go low.</p>}
                {!shot.line?.trim() && <p className="hint">This shot has no words in its script to caption.</p>}
                <p className="hint">
                  Captions show the script’s words, so if you said something different, change the script to match.
                </p>
              </>
            )}
          </section>
          <section className="panel" aria-label="Lettering">
            <h2>Lettering in every shot</h2>
            <Choices label="Font" value={text.font} options={FONTS} onChange={setText('font')} />
            <Color label="Highlight color" value={text.color} onChange={setText('color')} />
          </section>
        </div>
      </div>
    </>
  );
}
