import CaptionsInspector from './inspector/CaptionsInspector.jsx';
import MemberInspector from './inspector/MemberInspector.jsx';
import MusicInspector from './inspector/MusicInspector.jsx';
import ShotInspector from './inspector/ShotInspector.jsx';
import TitleInspector from './inspector/TitleInspector.jsx';
import VoiceInspector from './inspector/VoiceInspector.jsx';
import { useWorkspace } from './workspace.js';

const BY_KIND = {
  shot: ShotInspector,
  member: MemberInspector,
  voice: VoiceInspector,
  music: MusicInspector,
  title: TitleInspector,
  captions: CaptionsInspector,
};

/** The right side: everything about what is selected, and the only place it is changed. */
export default function Inspector() {
  const { sel } = useWorkspace();
  const Part = BY_KIND[sel.kind];
  return <Part />;
}
