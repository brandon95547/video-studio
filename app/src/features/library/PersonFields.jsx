import { Choices, Select } from '../../shared/ui/controls.jsx';
import { PERSON, personOf } from './options.js';

/** How a character looks as a real person, in the Realistic style. */
export default function PersonFields({ value, change }) {
  const person = personOf(value);
  const set = (key) => (next) => change((c) => ({ ...c, person: { ...personOf(c), [key]: next } }));
  return (
    <fieldset className="person">
      <legend>As a real person</legend>
      <p className="hint">
        How the Realistic style draws them. Skin, hair, eye and clothing colors come from above; of the extras, only
        glasses show.
      </p>
      {PERSON.map(([key, label, options]) =>
        options.length > 4 ? (
          <Select key={key} label={label} value={person[key]} options={options} onChange={set(key)} />
        ) : (
          <Choices key={key} label={label} value={person[key]} options={options} onChange={set(key)} />
        ),
      )}
    </fieldset>
  );
}
