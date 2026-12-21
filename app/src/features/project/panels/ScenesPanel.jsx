import { words } from '../../../shared/names.js';
import { libraryPicture } from '../../../shared/pictures.js';
import { Icon } from '../../../shared/ui/Icon.jsx';
import { useWorkspace } from '../workspace.js';
import { Body, Foot } from './Parts.jsx';

/** Every scene and where this video uses it. A shot's scene is chosen in the inspector. */
export default function ScenesPanel() {
  const { board, library } = useWorkspace();
  return (
    <>
      <Body>
        <ul className="scene-list">
          {Object.entries(library.scenes).map(([key, scene]) => {
            const used = board.shots.flatMap((s, i) => (s.scene === key ? [i + 1] : []));
            const name = scene.name ?? words(key);
            return (
              <li key={key} className="scene-row">
                <img src={libraryPicture('scenes', key, scene)} alt="" width="240" height="300" loading="lazy" />
                <span>
                  <strong>{name}</strong>
                  {scene.about && <span>{scene.about}</span>}
                  <span>{used.length ? `In shot ${used.join(', ')}` : 'Not in this video'}</span>
                  <a className="btn btn-small" href={`#/scenes/${key}`}>
                    <Icon name="pencil" />
                    Edit {name}
                  </a>
                </span>
              </li>
            );
          })}
        </ul>
      </Body>
      <Foot>
        <a className="link" href="#/scenes">
          New scenes are made in Scenes
        </a>
      </Foot>
    </>
  );
}
