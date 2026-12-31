import { useState } from 'react';

/** The workspace's side panes, whose width a person can drag. Widths in pixels. */
export const PANES = {
  panel: { label: 'Panel width', min: 288, max: 480, usual: 352 },
  inspector: { label: 'Inspector width', min: 288, max: 480, usual: 352 },
};
const KEY = 'studio-panes';

export function widthIn(pane, width) {
  const { min, max, usual } = PANES[pane];
  return Number.isFinite(width) ? Math.round(Math.min(max, Math.max(min, width))) : usual;
}

/** The widths kept from last time. Anything missing or damaged is the usual width. */
export function readWidths(text) {
  let kept = {};
  try {
    kept = JSON.parse(text) ?? {};
  } catch {
    // Not ours, or cut short: start over with the usual widths.
  }
  return Object.fromEntries(Object.keys(PANES).map((pane) => [pane, widthIn(pane, kept[pane])]));
}

/** [widths, setWidth(pane, pixels)], remembered in this browser. */
export function usePanes() {
  const [widths, setWidths] = useState(() => readWidths(localStorage.getItem(KEY)));
  const setWidth = (pane, width) => {
    const next = { ...widths, [pane]: widthIn(pane, width) };
    setWidths(next);
    localStorage.setItem(KEY, JSON.stringify(next));
  };
  return [widths, setWidth];
}

/** Between a laptop's width and this, there is no room for a panel and the inspector (workspace.css says the same). */
export const oneSide = () => window.matchMedia('(min-width: 64rem) and (max-width: 86.99rem)').matches;
