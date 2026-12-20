import { words } from '../../shared/names.js';
import { Choices, Color, Slider } from '../../shared/ui/controls.jsx';

const BARS = {
  shape: 'bars',
  at: [0, 1.9, 0],
  width: 3.2,
  height: 2.9,
  color: '#12b5d8',
  glow: 0.45,
};

export default function SceneForm({ value, change }) {
  const bars = value.props?.find((p) => p.shape === 'bars');
  const light = (i, key) => (next) =>
    change((s) => ({ ...s, lights: s.lights.map((l, n) => (n === i ? { ...l, [key]: next } : l)) }));
  const prop = (i) => (color) =>
    change((s) => ({ ...s, props: s.props.map((p, n) => (n === i ? { ...p, color } : p)) }));
  const toggleBars = (on) =>
    change((s) => ({
      ...s,
      props: on === 'on' ? [...(s.props ?? []), BARS] : s.props.filter((p) => p.shape !== 'bars'),
    }));
  return (
    <>
      <div className="field">
        <span className="label">Colors</span>
        <div className="colors">
          <Color label="Backdrop" value={value.backdrop} onChange={(backdrop) => change((s) => ({ ...s, backdrop }))} />
          <Color
            label="Room light"
            value={value.ambient.color}
            onChange={(color) => change((s) => ({ ...s, ambient: { ...s.ambient, color } }))}
          />
          {value.lights.map((l, i) => (
            <Color
              key={l.name}
              label={`${words(l.name)} light`}
              value={l.color ?? '#ffffff'}
              onChange={light(i, 'color')}
            />
          ))}
          {value.props?.map((p, i) => (
            <Color key={i} label={words(p.shape)} value={p.color} onChange={prop(i)} />
          ))}
        </div>
      </div>
      <Choices
        label="Bars that move with the sound"
        value={bars ? 'on' : 'off'}
        options={[
          ['on', 'On'],
          ['off', 'Off'],
        ]}
        onChange={(next) => next !== (bars ? 'on' : 'off') && toggleBars(next)}
      />
      <Slider
        label="Room light"
        min={0}
        max={3}
        value={value.ambient.strength}
        show={(v) => v.toFixed(2)}
        onChange={(strength) => change((s) => ({ ...s, ambient: { ...s.ambient, strength } }))}
      />
      {value.lights.map((l, i) => (
        <Slider
          key={l.name}
          label={`${words(l.name)} light`}
          min={0}
          max={600}
          step={10}
          value={l.power}
          onChange={light(i, 'power')}
        />
      ))}
    </>
  );
}
