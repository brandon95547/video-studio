import { Icon } from '../../../shared/ui/Icon.jsx';
import { editStyle, styleOf } from '../board.js';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

/** The art style of the whole video. */
export default function StylePanel() {
  const { board, change, library } = useWorkspace();
  const chosen = styleOf(board);
  return (
    <>
      <Body>
        <div className="card-grid" role="radiogroup" aria-label="Art style">
          {Object.entries(library.styles)
            .sort(([, a], [, b]) => a.order - b.order)
            .map(([key, style]) => (
              <button
                key={key}
                type="button"
                role="radio"
                aria-checked={key === chosen}
                className="pick-card style"
                onClick={() => change((b) => editStyle(b, key))}
              >
                <img
                  src={`/api/library/styles/${key}/picture`}
                  alt=""
                  width="720"
                  height="900"
                  loading="lazy"
                  decoding="async"
                />
                <span className="check" aria-hidden="true">
                  <Icon name="check" />
                </span>
                <span className="pick-card-words">
                  <strong>{style.name}</strong>
                  <span>{style.about}</span>
                </span>
              </button>
            ))}
        </div>
      </Body>
      <Foot>
        <Icon name="film" />
        Shots are drawn again in the new style.
      </Foot>
    </>
  );
}
