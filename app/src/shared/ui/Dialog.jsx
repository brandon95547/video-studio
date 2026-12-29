import { useEffect, useRef, useState } from 'react';
import { Button } from './controls.jsx';

export function Dialog({ title, onClose, children }) {
  const box = useRef(null);
  useEffect(() => {
    box.current.showModal();
    // The browser focuses the first control. autoFocus runs before the dialog shows, so it can't name another.
    box.current.querySelector('[data-first-focus]')?.focus();
  }, []);
  return (
    <dialog ref={box} className="dialog" onClose={onClose} aria-label={title}>
      <h2>{title}</h2>
      {children}
    </dialog>
  );
}

/** Asks before something is deleted. action: { title, text, label, run } */
export function Confirm({ action, onClose }) {
  const [error, setError] = useState('');
  const run = async () => {
    try {
      await action.run();
      onClose();
    } catch (e) {
      setError(e.message);
    }
  };
  return (
    <Dialog title={action.title} onClose={onClose}>
      <p>{action.text}</p>
      {error && <p className="notice bad">{error}</p>}
      <div className="dialog-actions">
        <Button onClick={onClose}>Cancel</Button>
        <Button kind="danger" onClick={run}>
          {action.label}
        </Button>
      </div>
    </Dialog>
  );
}
