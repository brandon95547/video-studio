import { useSyncExternalStore } from 'react';

const listen = (changed) => {
  window.addEventListener('hashchange', changed);
  return () => window.removeEventListener('hashchange', changed);
};

/** The address after #/ in its parts: #/video/my-video/shots is ['video', 'my-video', 'shots']. */
export function useRoute() {
  const hash = useSyncExternalStore(listen, () => window.location.hash);
  return hash.replace(/^#\/?/, '').split('/');
}

export function go(...parts) {
  window.location.hash = `#/${parts.join('/')}`;
}

/** Changes the address without a new step in the browser's history, as opening a panel does. */
export function swap(...parts) {
  window.location.replace(`#/${parts.filter(Boolean).join('/')}`);
}
