import { useEffect, useRef, useState } from 'react';
import { Icon } from './Icon.jsx';

/**
 * A button that opens a short list of actions. items: [{ label, about?, icon? (a name), danger?, run }].
 * It closes on a choice, a click elsewhere or Escape, and gives focus back to its button.
 */
export function Menu({ label, items, className = '', align = 'left', children }) {
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  const button = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const away = (e) => !box.current?.contains(e.target) && setOpen(false);
    const key = (e) => {
      if (e.key !== 'Escape') return;
      setOpen(false);
      button.current?.focus();
    };
    document.addEventListener('pointerdown', away);
    document.addEventListener('keydown', key);
    box.current.querySelector('[role=menuitem]')?.focus();
    return () => {
      document.removeEventListener('pointerdown', away);
      document.removeEventListener('keydown', key);
    };
  }, [open]);
  const choose = (item) => {
    setOpen(false);
    button.current?.focus();
    item.run();
  };
  return (
    <span className="menu-anchor" ref={box}>
      <button
        ref={button}
        type="button"
        className={className}
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {children}
      </button>
      {open && (
        <span className={`menu ${align}`} role="menu">
          {items.map((item) => (
            <button
              key={item.label}
              type="button"
              role="menuitem"
              className={item.danger ? 'danger' : ''}
              onClick={() => choose(item)}
            >
              {item.icon && <Icon name={item.icon} />}
              <span>
                {item.label}
                {item.about && <span className="sub">{item.about}</span>}
              </span>
            </button>
          ))}
        </span>
      )}
    </span>
  );
}
