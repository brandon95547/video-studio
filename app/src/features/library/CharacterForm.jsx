import { Button, Choices, Color, Slider } from '../../shared/ui/controls.jsx';
import { COLORS, EARS, EXTRAS, HAIR, SIZES, surprise } from './options.js';
import PersonFields from './PersonFields.jsx';

export default function CharacterForm({ value, change }) {
  const set = (key) => (next) => change((c) => ({ ...c, [key]: next }));
  return (
    <>
      <Button onClick={() => change(surprise)}>Surprise me</Button>
      <Choices label="Ears" value={value.ears ?? 'human'} options={EARS} onChange={set('ears')} />
      <Choices label="Hair" value={value.hair} options={HAIR} onChange={set('hair')} />
      <Choices many label="Extras" value={value.extras ?? []} options={EXTRAS} onChange={set('extras')} />
      <div className="field">
        <span className="label">Colors</span>
        <div className="colors">
          {COLORS.map(([key, label]) => (
            <Color
              key={key}
              label={label}
              value={value.colors[key]}
              onChange={(next) => change((c) => ({ ...c, colors: { ...c.colors, [key]: next } }))}
            />
          ))}
        </div>
      </div>
      {SIZES.map(([key, label, min, max]) => (
        <Slider
          key={key}
          label={label}
          min={min}
          max={max}
          value={value[key] ?? 1}
          show={(v) => `${Math.round(v * 100)}%`}
          onChange={set(key)}
        />
      ))}
      <PersonFields value={value} change={change} />
    </>
  );
}
