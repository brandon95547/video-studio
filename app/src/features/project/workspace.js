import { createContext, lazy, useContext } from 'react';

/**
 * What every part of a video's workspace shares: the storyboard and how to change it, what is selected,
 * and which panel is open. Given by ProjectPage.
 */
export const Workspace = createContext(null);
export const useWorkspace = () => useContext(Workspace);

/** The tools on the left rail, in order: [key, name, icon, what it is for, panel]. Each panel loads the first time it opens. */
export const TOOLS = [
  [
    'script',
    'Script',
    'script',
    'What is said and what happens, shot by shot.',
    lazy(() => import('./panels/ScriptPanel.jsx')),
  ],
  [
    'characters',
    'Characters',
    'users',
    'Drag one onto the picture to put them in the shot you are on.',
    lazy(() => import('./panels/CharactersPanel.jsx')),
  ],
  [
    'scenes',
    'Scenes',
    'image',
    'Backdrops, lights and props. Choose a shot’s scene in the inspector.',
    lazy(() => import('./panels/ScenesPanel.jsx')),
  ],
  ['moves', 'Moves', 'move', 'What a character does in a shot.', lazy(() => import('./panels/MovesPanel.jsx'))],
  [
    'sound',
    'Sound',
    'mic',
    'Give a shot a voice, a song or your own face. The characters copy it.',
    lazy(() => import('./panels/SoundPanel.jsx')),
  ],
  [
    'style',
    'Style',
    'palette',
    'One art style for the whole video. Who is in it and what they do stay the same.',
    lazy(() => import('./panels/StylePanel.jsx')),
  ],
  [
    'text',
    'Text',
    'type',
    'The lettering of titles and captions in every shot.',
    lazy(() => import('./panels/TextPanel.jsx')),
  ],
];
export const VIDEOS = 'videos'; // the drawer of videos made, at the right

/** Older addresses still open the right place: #/video/name/voice is the Sound panel now. */
const OLD = { voice: 'sound', watch: VIDEOS, shots: '' };
export const placeOf = (step = '') => OLD[step] ?? step;
