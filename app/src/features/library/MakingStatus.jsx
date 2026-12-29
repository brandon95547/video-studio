import { Button } from '../../shared/ui/controls.jsx';
import { summary } from './making.js';

/** The character being made, in the top bar of every page: how far it is, then how it ended. Opens its dialog. */
export default function MakingStatus({ making, onOpen }) {
  const told = summary(making);
  return (
    <>
      <span className="sr-only" role="status">
        {told && !making.now ? told.label : ''}
      </span>
      {told && (
        <Button size="small" icon={told.icon} aria-label={told.label} title={told.label} onClick={onOpen}>
          <span className="making-name">{making.run.title}</span>
          <span className="making-word">{told.word}</span>
        </Button>
      )}
    </>
  );
}
