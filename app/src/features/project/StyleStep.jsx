import { editStyle, styleOf } from './board.js';

/** The art style of the whole video. The characters and their acting stay the same in any of them. */
export default function StyleStep({ board, change, library }) {
  const chosen = styleOf(board);
  // Each style is followed by its own variations.
  const styles = Object.entries(library.styles);
  const mains = styles.filter(([, s]) => !s.group);
  const ordered = mains.flatMap(([key, s]) => [[key, s], ...styles.filter(([, other]) => other.group === key)]);
  return (
    <>
      <p className="lead">
        One art style for the whole video. Change it whenever you like: the characters, their voices and what they do
        stay the same.
      </p>
      <fieldset className="looks">
        <legend className="sr-only">Art style</legend>
        {ordered.map(([key, style]) => (
          <label key={key} className="look">
            <input
              type="radio"
              name="style"
              className="sr-only"
              checked={key === chosen}
              onChange={() => change((b) => editStyle(b, key))}
            />
            <img
              src={`/api/library/styles/${key}/picture`}
              alt=""
              width="720"
              height="900"
              loading="lazy"
              decoding="async"
            />
            <strong>{style.name}</strong>
            <span className="muted">{style.about}</span>
          </label>
        ))}
      </fieldset>
    </>
  );
}
