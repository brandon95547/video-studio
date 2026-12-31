import { useId } from 'react';
import { Icon } from './Icon.jsx';

/** kind: plain, primary, quiet or danger. size: small (28 px) or the usual. icon: an icon before the words. */
export function Button({ kind = 'plain', size = '', icon, className = '', children, ...rest }) {
  const shape = size ? `btn-${size}` : '';
  return (
    <button type="button" className={`btn btn-${kind} ${shape} ${className}`} {...rest}>
      {icon && <Icon name={icon} />}
      {children}
    </button>
  );
}

export function Field({ label, hint, children }) {
  const id = useId();
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children(id)}
      {hint && <p className="hint">{hint}</p>}
    </div>
  );
}

/** Looks like a button, and asks for a file. */
export function FileButton({ accept, disabled, onFile, children }) {
  return (
    <label className={`btn btn-plain ${disabled ? 'is-off' : ''}`}>
      {children}
      <input
        type="file"
        className="sr-only"
        accept={accept}
        disabled={disabled}
        onChange={(e) => {
          const [file] = e.target.files;
          e.target.value = '';
          if (file) onFile(file);
        }}
      />
    </label>
  );
}

/** A choice from a list too long for buttons. options: [[value, label], …] */
export function Select({ label, hint, value, options, onChange }) {
  return (
    <Field label={label} hint={hint}>
      {(id) => (
        <select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
          {options.map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}

/** A few choices as buttons. With `many`, value is a list and each one turns on and off. */
export function Choices({ label, value, options, onChange, many = false }) {
  const on = (key) => (many ? value.includes(key) : value === key);
  const pick = (key) => {
    if (!many) onChange(key);
    else onChange(on(key) ? value.filter((v) => v !== key) : [...value, key]);
  };
  return (
    <div className="field" role="group" aria-label={label}>
      <span className="label">{label}</span>
      <div className="choices">
        {options.map(([key, name]) => (
          <button key={key} type="button" aria-pressed={on(key)} onClick={() => pick(key)}>
            {name}
          </button>
        ))}
      </div>
    </div>
  );
}

export function Slider({ label, value, min, max, step = 0.05, show = (v) => v, onChange }) {
  return (
    <Field label={label}>
      {(id) => (
        <div className="slider">
          <input
            id={id}
            type="range"
            min={min}
            max={max}
            step={step}
            value={value}
            onChange={(e) => onChange(Number(e.target.value))}
          />
          <output htmlFor={id}>{show(value)}</output>
        </div>
      )}
    </Field>
  );
}

export function Color({ label, value, onChange }) {
  const id = useId();
  return (
    <div className="color">
      <input id={id} type="color" value={value} onChange={(e) => onChange(e.target.value)} />
      <label htmlFor={id}>{label}</label>
    </div>
  );
}

export function SaveState({ busy, error }) {
  return (
    <span className={`save-state ${error ? 'bad' : ''}`} role="status">
      {!error && !busy && <Icon name="check" />}
      {error || <span className="word">{busy ? 'Saving…' : 'Saved'}</span>}
    </span>
  );
}
