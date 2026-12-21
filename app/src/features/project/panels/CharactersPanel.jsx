import { words } from '../../../shared/names.js';
import { libraryPicture } from '../../../shared/pictures.js';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { addMember, MAX_CAST } from '../board.js';
import { CHARACTER } from '../Viewer.jsx';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

/** Every character, to drag into the shot on screen. Designing them is on the Characters page. */
export default function CharactersPanel() {
  const { board, change, shot, library } = useWorkspace();
  const at = board.shots.indexOf(shot);
  const full = shot.cast.length >= MAX_CAST;
  const put = (key) => change((b) => addMember(b, shot.id, key));
  return (
    <>
      <Body>
        <ul className="card-grid">
          {Object.entries(library.characters).map(([key, character]) => {
            const name = character.name ?? words(key);
            const inIt = shot.cast.some((m) => m.character === key);
            return (
              <li
                key={key}
                className="pick-card"
                draggable={!full}
                onDragStart={(e) => {
                  e.dataTransfer.setData(CHARACTER, key);
                  e.dataTransfer.effectAllowed = 'copy';
                }}
              >
                <img
                  src={libraryPicture('characters', key, character)}
                  alt=""
                  width="240"
                  height="300"
                  loading="lazy"
                />
                {inIt && <span className="chip ok in">In this shot</span>}
                <span className="pick-card-words">
                  <strong>{name}</strong>
                  <span>{character.about}</span>
                </span>
                <span className="pick-card-tools">
                  <button
                    type="button"
                    className="btn btn-small"
                    disabled={full}
                    onClick={() => put(key)}
                    aria-label={`Put ${name} in shot ${at + 1}`}
                  >
                    <Icon name="plus" />
                    Shot {at + 1}
                  </button>
                  <a
                    className="btn btn-quiet btn-small btn-icon"
                    href={`#/characters/${key}`}
                    aria-label={`Edit ${name}`}
                  >
                    <Icon name="pencil" />
                  </a>
                </span>
              </li>
            );
          })}
        </ul>
      </Body>
      <Foot>
        {full ? `Shot ${at + 1} has ${MAX_CAST}, the most a shot can have.` : `Up to ${MAX_CAST} in a shot.`}
        <a className="link push" href="#/characters">
          New characters are made in Characters
        </a>
      </Foot>
    </>
  );
}
