import { ago, clock } from '../../shared/names.js';
import { go } from '../../shared/route.js';
import { Icon } from '../../shared/ui/Icon.jsx';
import { Menu } from '../../shared/ui/Menu.jsx';
import { SHAPES, shots } from './shapes.js';

/** One video: its first picture, where it stands (stands: { word, kind }, once known) and its menu. */
export default function VideoCard({ project, stands, onCopy, onDelete }) {
  return (
    <li className="video-card">
      <a href={`#/video/${project.name}`}>
        <span className={`video-thumb ${project.format}`}>
          {project.picture ? (
            <>
              <img className="blur" src={project.picture} alt="" loading="lazy" />
              <img className="still" src={project.picture} alt="" loading="lazy" />
            </>
          ) : (
            <span className="none">
              <Icon name="image" />
              No pictures yet
            </span>
          )}
          {stands && <span className={`chip stands ${stands.kind ?? ''}`}>{stands.word}</span>}
          <span className="chip shape">{SHAPES[project.format]}</span>
          <span className="chip length">{clock(project.seconds)}</span>
        </span>
        <span className="video-info">
          <strong title={project.title}>{project.title}</strong>
          <span>
            {shots(project.shots)} · Edited {ago(project.changed)}
          </span>
        </span>
      </a>
      <Menu
        label={`More for ${project.title}`}
        className="btn btn-quiet btn-icon btn-small more"
        align="right"
        items={[
          { label: 'Open', icon: 'pencil', run: () => go('video', project.name) },
          { label: 'Duplicate', icon: 'layers', run: () => onCopy(project) },
          { label: 'Move to Trash…', icon: 'trash', danger: true, run: () => onDelete(project) },
        ]}
      >
        <Icon name="more" />
      </Menu>
    </li>
  );
}
