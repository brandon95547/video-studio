import { words } from '../../../shared/names.js';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { movesInGroups, setAction } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

/** What the selected character does in their shot. */
export default function MovesPanel() {
  const { board, change, shot, sel, library } = useWorkspace();
  const member = sel.kind === 'member' ? shot.cast[sel.index] : null;
  const character = member && library.characters[member.character];
  const at = board.shots.indexOf(shot);
  const groups = movesInGroups(character, library.moves);
  const count = Object.keys(library.moves).length + 3;
  return (
    <>
      <Body>
        {member ? (
          <p className="for-who">
            Choosing for <b>{character?.name ?? words(member.character)}</b> in shot {at + 1}
          </p>
        ) : (
          <p className="note">Select a character in a shot, in the inspector, to give them a move.</p>
        )}
        {groups.map(([group, moves]) => (
          <div key={group} className="move-group" role="group" aria-label={group}>
            <h3>{group}</h3>
            {moves.map(([key, name, about]) => (
              <button
                key={key}
                type="button"
                className="move"
                disabled={!member}
                aria-pressed={(member?.action ?? 'idle') === key && Boolean(member)}
                onClick={() => change((b) => setAction(b, shot.id, sel.index, key, library.moves))}
              >
                <strong>{name}</strong>
                {about && <span>{about}</span>}
                <span className="check" aria-hidden="true">
                  <Icon name="check" />
                </span>
              </button>
            ))}
          </div>
        ))}
      </Body>
      <Foot>
        <Icon name="move" />
        {character?.figure && !character.skeleton
          ? 'Made from a picture, so it stands or dances. Its page can let it try every move.'
          : `${count} moves. Each one works on every designed character.`}
      </Foot>
    </>
  );
}
